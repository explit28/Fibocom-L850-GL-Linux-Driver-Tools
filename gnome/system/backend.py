# SPDX-License-Identifier: GPL-3.0-or-later
"""One short-lived process per socket request. No client-supplied commands."""
import time, ipaddress, fcntl, json, os, re, socket, struct, subprocess, sys
from pathlib import Path
from contextlib import contextmanager

ROOT = Path('/var/lib/l850-spat51')
RPC = Path('/usr/lib/xmm7360-pci-spat/rpc')
NET = Path('/sys/class/net/wwan0')
DEFAULT = 'Default'
IP = '/usr/bin/ip'

class Fail(Exception):
    pass

def call(argv, seconds=5):
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, timeout=seconds, text=True, errors='replace', cwd='/',
        env={'PATH':'/usr/bin:/bin', 'HOME':'/root', 'LANG':'C.UTF-8', 'PYTHONDONTWRITEBYTECODE':'1'})

def local_session(uid):
    # Only permit the configured account while its local graphical session is active.
    cmd = '/usr/bin/loginctl'
    display = call([cmd, 'show-user', str(uid), '-p', 'Display', '--value']).stdout.strip()
    if not re.fullmatch('[a-zA-Z0-9_]+', display):
        return False
    data = call([cmd,'show-session',display,'-p','User','-p','Remote','-p','Active','-p','Type']).stdout
    props = dict(line.split('=',1) for line in data.splitlines() if '=' in line)
    return (props.get('User') == str(uid) and props.get('Remote') == 'no'
            and props.get('Active') == 'yes' and props.get('Type') in ('wayland','x11'))

def validate(apn):
    return isinstance(apn,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}', apn) is not None

def default_apn():
    try:
        for line in Path('/etc/xmm7360').read_text(errors='replace').splitlines():
            match = re.fullmatch(r'''\s*(?:--)?apn\s*(?:=|:|\s)\s*['"]?([A-Za-z0-9._-]+)['"]?\s*(?:[#;].*)?''', line, re.I)
            if match and validate(match[1]):
                return match[1]
    except OSError:
        pass
    return ''

def config():
    # Keep profiles.json intact for rollback. Import only populated legacy slots.
    target = ROOT / 'profiles-25.json'
    if target.exists():
        cfg = json.loads(target.read_text())
    else:
        cfg = dict(profile=DEFAULT, apns={DEFAULT: ''}, interval=30)
        legacy = ROOT / 'profiles.json'
        if legacy.exists():
            old = json.loads(legacy.read_text())
            for name, value in old.get('apns', {}).items():
                if name != 'SPAT' and validate(value):
                    cfg['apns'][name] = value
            if old.get('profile') in cfg['apns']:
                cfg['profile'] = old['profile']
            cfg['interval'] = old.get('interval', 30)
    # An empty override follows SPAT without ever writing /etc/xmm7360.
    cfg['inherited'] = not cfg['apns'][DEFAULT]
    if cfg['inherited']:
        cfg['apns'][DEFAULT] = default_apn()
    return cfg

def update_profiles(args):
    with (ROOT / 'profile.lock').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        cfg = config()
        entries = cfg['apns']
        action = args[0]
        if action in ('select', 'delete') and len(args) == 2:
            name = args[1]
            if name not in entries:
                raise Fail('Profile not found.')
            if action == 'select':
                cfg['profile'] = name
            else:
                if name == DEFAULT:
                    raise Fail('The default profile cannot be deleted or renamed.')
                del entries[name]
                if cfg['profile'] == name:
                    cfg['profile'] = DEFAULT
        elif (action in ('save', 'add') and len(args) == 4) or (action == 'edit' and len(args) == 5):
            name, apn, poll = args[-3:]
            original = args[1] if action == 'edit' else name
            if action == 'edit' and original not in entries:
                raise Fail('Profile not found.')
            if action == 'edit' and original == DEFAULT and name != DEFAULT:
                raise Fail('The default profile cannot be deleted or renamed.')
            if (not re.fullmatch(r'[^\W_][\w .()-]{0,39}', name) or name != name.strip()
                    or name.casefold() in ('standard', 'spat')):
                raise Fail('Use 1–40 characters. Start with a letter or digit. Standard and SPAT are reserved.')
            if poll not in ('0','15','30','60','120'):
                raise Fail('Invalid profile or interval.')
            if any(k.casefold() == name.casefold() and (action == 'add' or k != original) for k in entries):
                raise Fail('A profile with this name already exists.')
            if name not in entries and action != 'edit' and len(entries) >= 64:
                raise Fail('Up to 64 profiles are supported.')
            if not validate(apn) and not (name == DEFAULT and apn == ''):
                raise Fail('Invalid APN. Use 1–100 letters, digits, dots, underscores or hyphens. Start with a letter or digit.')
            if original != name:
                del entries[original]
            if name == DEFAULT:
                cfg['inherited'] = not apn
            entries[name] = apn
            cfg.update(profile=name, interval=int(poll))
        else:
            raise Fail('Invalid arguments.')
        if cfg.pop('inherited'):
            entries[DEFAULT] = ''
        tmp = ROOT / 'profiles-25.new'
        tmp.write_text(json.dumps(cfg))
        tmp.replace(ROOT / 'profiles-25.json')
        return config()


def state():
    ready = ((NET/'device/driver').resolve().name == 'xmm7360'
             and (NET/'device/vendor').read_text().strip() == '0x8086'
             and (NET/'device/device').read_text().strip() == '0x7360'
             and Path('/dev/xmm0/rpc').is_char_device())
    if not ready:
        return {'ready':False, 'up':False, 'ip':False, 'route':False}
    devs = json.loads(call([IP,'-j','addr','show','dev','wwan0']).stdout or '[]')
    if not devs:
        raise Fail('wwan0 disappeared.')
    dev = devs[0]
    up = 'UP' in dev.get('flags',[])
    return dict(ready=True, up=up,
        ip=up and any(x.get('family')=='inet' and x.get('scope')=='global' and x.get('local') for x in dev.get('addr_info',[])),
        route=up and bool(call([IP,'-4','route','show','default','dev','wwan0']).stdout.strip()))

def running():
    with (ROOT/'busy').open('a+') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
            return None
        except BlockingIOError:
            f.seek(0)
            op = f.read(12).strip()
            return op if op in ('on','off','radio','probe') else 'busy'

@contextmanager
def lock(action):
    with (ROOT/'busy').open('a+') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Fail('Modem busy. Check l850ctl status.')
        f.truncate(0)
        f.write(action)
        f.flush()
        try:
            yield
        finally:
            f.truncate(0)

def last():
    p = ROOT/'last.json'
    return json.loads(p.read_text()) if p.exists() else None

def record(data):
    tmp = ROOT/'last.tmp'
    tmp.write_text(json.dumps(data))
    tmp.replace(ROOT/'last.json')

def classify(text):
    # Only known markers. Never write verbatim device or SIM output.
    step = 'SPAT started'
    error = None
    markers = (
        ('UtaMsSmsInit','Initializing modem'),
        ('UtaMsSimOpenReq','Accessing SIM'),
        ('UtaMsCallPsAttachApnConfigReq','Configuring APN'),
        ('UtaMsNetAttachReq','Network registration'),
        ('Attach failed - waiting','Waiting for network registration'),
        ('Attach failed again','Network registration failed'),
        ("IP address couldn't be fetched",'Waiting for IP address'),
        ('IP address:','Modem reported an IP address'),
        ('UtaMsCallPsConnectReq','Data session'),
        ('UtaRPCPsConnectToDatachannelReq','Data channel'),
        ('UtaRPCPSConnectSetupReq','Setting up data channel'))
    for line in text.splitlines():
        for needle,desc in markers:
            if needle in line:
                step = desc
        for word in ('ModuleNotFoundError','ImportError','PermissionError','TimeoutError',
                     'FileNotFoundError','Read-only file system','NetlinkError','ValueError',
                     'RuntimeError','Device or resource busy','Network is down','OSError',
                     'ConnectionError','BrokenPipeError','Traceback (most recent call last)',
                     'unrecognized arguments','required:','File exists','Operation not permitted'):
            if word in line:
                error=word
    return step,error

def channel(apn):
    """Run the packaged SPAT utility in a private child. No changes to its files."""
    import ipaddress, runpy
    if not validate(apn):
        raise Fail('Check APN.')
    sys.path.insert(0,str(RPC))
    import configargparse, rpc
    parse = configargparse.ArgumentParser.parse_known_args
    get_ip = rpc.get_ip
    execute = rpc.XMMRPC.execute
    flags = {'config':False, 'setup':False}
    dns = []

    def options(parser,*args,**kwargs):
        cfg,extras=parse(parser,*args,**kwargs)
        if hasattr(cfg,'nodefaultroute') and hasattr(cfg,'dbus') and hasattr(cfg,'noresolv'):
            cfg.apn=apn
            cfg.dbus=False
            cfg.nodefaultroute=True
            cfg.noresolv=True
            flags['config']=True
        return cfg,extras

    def capture(*args,**kwargs):
        result=get_ip(*args,**kwargs)
        if result[0] and isinstance(result[1],dict):
            for value in result[1].get('v4',[]):
                try:
                    addr=ipaddress.IPv4Address(str(value))
                except ValueError:
                    continue
                if not (addr.is_unspecified or addr.is_loopback or addr.is_multicast or
                        addr.is_link_local or addr.is_reserved) and str(addr) not in dns:
                    dns.append(str(addr))
        return result

    def observe(self,cmd,*args,**kwargs):
        response=execute(self,cmd,*args,**kwargs)
        if cmd=='UtaRPCPSConnectSetupReq' and response.get('type')=='response':
            content=response.get('content',[])
            flags['setup']=bool(content and content[0]==0)
        return response

    configargparse.ArgumentParser.parse_known_args=options
    rpc.get_ip=capture
    rpc.XMMRPC.execute=observe
    program=RPC/'open_xdatachannel.py'
    sys.argv=[str(program),'--apn',apn,'--nodefaultroute','--noresolv']
    try:
        runpy.run_path(str(program),run_name='__main__')
    except SystemExit as exc:
        # This version of SPAT uses 1 even after a successful non-D-Bus setup.
        if exc.code not in (0,1,None):
            return 2
    if not flags['config'] or not flags['setup']:
        return 3
    print('L850_SETUP_OK '+','.join(dns[:3]), flush=True)
    return 0

def routes():
    result=call([IP,'-4','route','show','default','dev','wwan0'])
    if result.returncode:
        raise Fail('Cannot read LTE routes.')
    return result.stdout.strip()

def add_route():
    if routes():
        return 'existing'
    result=call([IP,'-4','route','add','default','dev','wwan0','metric','1000'])
    if result.returncode and not routes():
        raise Fail('Cannot add LTE route. Check ip -4 route.')
    return 'existing' if result.returncode else 'metric-1000'

DNS_MARK = ROOT/'link-dns'
RESOLVE = '/usr/bin/resolvectl'

def link_dns(servers):
    if not servers:
        return 'no-modem-dns'
    if not Path(RESOLVE).is_file() or not Path('/run/systemd/resolve/io.systemd.Resolve').exists():
        return 'system-default'
    try:
        if call([RESOLVE,'dns','wwan0',*servers],3).returncode:
            return 'system-default'
        DNS_MARK.touch(mode=0o600)
        return 'resolved-wwan0'
    except (OSError,subprocess.TimeoutExpired):
        return 'check-dns'

def drop_link():
    if DNS_MARK.exists() and Path(RESOLVE).is_file():
        try:
            if not call([RESOLVE,'revert','wwan0'],3).returncode:
                DNS_MARK.unlink(missing_ok=True)
        except (OSError,subprocess.TimeoutExpired):
            pass
    if call([IP,'link','set','dev','wwan0','down']).returncode:
        raise Fail('Disconnect failed.')
    # Normally the kernel has already removed the route when the link goes down.
    if any(re.search(r'\bmetric 1000\b',line) for line in routes().splitlines()):
        call([IP,'-4','route','del','default','dev','wwan0','metric','1000'])


def connect(argv,name):
    import signal, time
    from datetime import datetime
    started=time.monotonic()
    report={'mode':'full','started':datetime.now().astimezone().isoformat(timespec='seconds'),
            'profile':name,'phase':'Start','timeout':False}
    record(report)
    proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,cwd='/',start_new_session=True,
        env={'PATH':'/usr/bin:/bin','HOME':'/root','LANG':'C.UTF-8',
             'PYTHONUNBUFFERED':'1','PYTHONDONTWRITEBYTECODE':'1'})
    try:
        raw,_=proc.communicate(timeout=105)
    except subprocess.TimeoutExpired:
        report['timeout']=True
        try:
            os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
        raw,_=proc.communicate()
    text=raw.decode('utf-8','replace')
    phase,problem=classify(text)
    result=re.search(r'^L850_SETUP_OK ([0-9.,]*)$',text,re.MULTILINE)
    report.update(phase=phase,problem=problem,exit_code=proc.returncode,
                  seconds=round(time.monotonic()-started,1))
    record(report)
    if report['timeout']:
        raise Fail('Timed out. Last step: '+phase)
    if not result or proc.returncode!=0:
        msg=problem or ('Network registration failed' if phase=='Network registration failed' else 'Data channel unconfirmed')
        report['problem']=msg
        record(report)
        raise Fail('SPAT: '+phase+' / '+msg)
    try:
        if not state()['ip']:
            raise Fail('No IPv4 address on wwan0.')
        report['route_setup']=add_route()
        if not routes():
            raise Fail('Missing IPv4 route.')
        servers=[v for v in result[1].split(',') if v]
        report['dns_setup']=link_dns(servers)
        report.update(phase='Data channel established',problem=None)
        record(report)
        return servers
    except Fail as e:
        report.update(phase='IPv4 configuration',problem=str(e))
        record(report)
        raise

SESSION=ROOT/'resume-23.json'

def identity(name,apn):
    # ip addr still exposes the negotiated /32 when the interface is down.
    devs=json.loads(call([IP,'-j','-4','addr','show','dev','wwan0']).stdout or '[]')
    if not devs:
        return None
    dev=devs[0]
    addrs=[a['local'] for a in dev.get('addr_info',[]) if
           a.get('family')=='inet' and a.get('scope')=='global' and a.get('local')]
    if len(addrs)!=1 or not dev.get('ifindex'):
        return None
    return dict(boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                pci=str((NET/'device').resolve(strict=True)), index=dev['ifindex'],
                address=addrs[0], profile=name, apn=apn)

def remember(name,apn,servers):
    key=identity(name,apn)
    if not key:
        return False
    store_session(dict(key=key,dns=servers))
    return True

def store_session(data):
    tmp = SESSION.with_suffix('.tmp')
    tmp.write_text(json.dumps(data))
    tmp.replace(SESSION)

def session_data():
    try:
        data = json.loads(SESSION.read_text())
    except FileNotFoundError:
        return None
    if data['key']['profile'] == 'SPAT':
        data['key']['profile'] = DEFAULT
    return data

def cached(name,apn):
    data = session_data()
    if data and data['key'] == identity(name,apn):
        return data
    return None

def describe(s, cfg):
    name = cfg['profile']
    s.update(version='2.5', profile=name, apn=cfg['apns'][name], interval=cfg['interval'],
             active_profile=None, active_apn=None)
    # Configuration can change while a data channel remains open.
    if s['up'] and s['ip']:
        data = session_data()
        if data:
            key = data['key']
            if identity(key['profile'], key['apn']) == key:
                s.update(active_profile=key['profile'], active_apn=key['apn'])
    return s


def adopt(s,name,apn):
    # Explicit, user-confirmed migration of a working 2.2 connection only.
    from datetime import datetime
    old=last() or {}
    try:
        age=time.time()-datetime.fromisoformat(old['started']).timestamp()
    except (ValueError,TypeError,KeyError):
        raise Fail('No previous connection found.')
    if (not (s['up'] and s['ip'] and s['route']) or old.get('profile')!=name
            or old.get('phase') not in ('Datenkanal eingerichtet','Data channel established') or old.get('exit_code')!=0
            or old.get('problem') or old.get('mode') or old.get('timeout')
            or not -1<=age<=time.clock_gettime(time.CLOCK_BOOTTIME)+1):
        raise Fail('No matching active 2.2 session from this boot.')
    if old.get('dns_setup')=='resolved-wwan0':
        raise Fail('2.2 configured link DNS. Cannot adopt without its DNS server list.')
    if not remember(name,apn,[]):
        raise Fail('Expected one IPv4 address on wwan0.')
    return dict(version='2.5',profile=name,adopted=True)

def resume(data,was_up):
    from datetime import datetime
    key=data['key']
    start=time.monotonic()
    report=dict(mode='resume',started=datetime.now().astimezone().isoformat(timespec='seconds'),
                profile=key['profile'],phase='Activating LTE link',timeout=False)
    record(report)
    raised=False
    try:
        if not was_up:
            if call([IP,'link','set','dev','wwan0','up']).returncode:
                raise Fail('Could not activate wwan0.')
            raised=True
        for attempt in range(13):
            if state()['ip']:
                break
            if attempt==12:
                raise Fail('IPv4 unavailable after activation.')
            time.sleep(0.25)
        if identity(key['profile'],key['apn'])!=key:
            raise Fail('Address or device changed.')
        report['route_setup']=add_route()
        if not routes():
            raise Fail('Missing LTE route.')
        dns=[str(ipaddress.IPv4Address(x)) for x in data['dns'][:3]]
        report['dns_setup']=link_dns(dns) if dns else 'system-default'
        report.update(phase='LTE link resumed',problem=None,exit_code=0)
    except (Fail,OSError,ValueError,subprocess.TimeoutExpired) as exc:
        msg=str(exc) if isinstance(exc,Fail) else 'Check LTE link.'
        report.update(problem=msg,exit_code=1,timeout=isinstance(exc,subprocess.TimeoutExpired))
        if raised:
            drop_link()
        raise Fail(msg)
    finally:
        report['seconds']=round(time.monotonic()-start,2)
        record(report)

def command(args):
    if args==['profiles']:
        return config()
    if args==['last']:
        return {'last':last()}
    if args and args[0] in ('save','add','edit','select','delete'):
        if args[0] == 'edit' and len(args) == 5 and args[1] != args[2]:
            # A pure rename should retain a usable channel, including when down.
            with lock('rename'):
                old, new, apn = args[1:4]
                data = session_data()
                result = update_profiles(args)
                if data and data['key']['profile'] == old and data['key']['apn'] == apn:
                    data['key']['profile'] = new
                    store_session(data)
                return result
        return update_profiles(args)
    if len(args)==3 and args[0]=='adopt':
        with lock('adopt'):
            cfg=config()
            name,apn=args[1:]
            if name!=cfg['profile'] or not validate(apn) or apn!=cfg['apns'][name]:
                raise Fail('Profile or APN mismatch.')
            return adopt(state(),name,apn)
    if args not in (['status'],['radio'],['probe'],['on'],['off'],['resume'],['forget']):
        raise Fail('Unknown command.')
    if args==['status'] or (args==['radio'] and running()):
        cfg=config()
        return dict(describe(state(), cfg), busy=running(), last=last())
    with lock(args[0]):
        cfg=config()
        s = state()
        name = cfg['profile']
        apn = cfg['apns'][name]
        if args==['forget']:
            if s['up']:
                raise Fail('Run l850ctl off first.')
            SESSION.unlink(missing_ok=True)
            return dict(version='2.5',forgotten=True)
        if args in (['on'],['off'],['resume']):
            if not s['ready']:
                raise Fail('Missing SPAT, wwan0 or RPC.')
            if args==['off']:
                drop_link()
            else:
                if not validate(apn):
                    raise Fail('Check APN.')
                data=cached(name,apn)
                if data:
                    if not s['up'] or not s['route']:
                        resume(data,s['up'])
                elif args==['resume']:
                    raise Fail('No matching session. No new connection started.')
                elif s['up']:
                    if SESSION.exists() or not (s['ip'] and s['route']):
                        raise Fail('Check the active connection. Disconnect before switching profiles.')
                else:
                    SESSION.unlink(missing_ok=True)
                    argv=['/usr/bin/python3','-I','-B','-u',str(Path(__file__).resolve()),'--channel',apn]
                    try:
                        servers=connect(argv,name)
                    except (Fail,subprocess.TimeoutExpired):
                        if state()['up']:
                            drop_link()
                        raise
                    if state()['route']:
                        remember(name,apn,servers)
            s=state()
        describe(s, config())
        if s['ready'] and (args == ['probe'] or (args == ['radio'] and s['up'] and s['ip'])):
            try:
                proc = call(['/usr/bin/python3','-I','-B','/usr/local/lib/l850-spat51/radio.py'],8)
                s.update(json.loads(proc.stdout))
            except (subprocess.TimeoutExpired, ValueError, OSError):
                s['radio_error'] = True
        if args in (['on'],['resume']):
            s['last'] = last()
        return s

def handle(client):
    uid = struct.unpack('3i',client.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]
    if uid != int(sys.argv[1]) or not local_session(uid):
        raise Fail('An active local GNOME session is required.')
    client.settimeout(4)
    line = client.makefile('rb').readline(2049)
    if len(line)>2048 or not line.endswith(b'\n'):
        raise Fail('Invalid request.')
    args = json.loads(line)
    if type(args) is not list or not all(type(a) is str for a in args):
        raise Fail('Invalid arguments.')
    return command(args)

if __name__ == '__main__':
    os.umask(0o077)
    if len(sys.argv)==3 and sys.argv[1]=='--channel':
        sys.exit(channel(sys.argv[2]))
    with socket.socket(fileno=0) as client:
        try:
            result = handle(client)
        except Fail as e:
            result = {'error':str(e)}
        except subprocess.TimeoutExpired:
            result = {'error':'Timed out. Check status.'}
        except Exception as e:
            result = {'error':'Check status ('+type(e).__name__+').'}
        client.sendall((json.dumps(result)+'\n').encode())
