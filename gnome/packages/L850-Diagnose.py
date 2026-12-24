#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-3.0-or-later
"""L850-GNOME51 v2.1: atomic diagnostic update for v2 only.
Usage: sudo /usr/bin/python3 -I L850-Diagnose.py [--rollback]
Does not initiate a connection or change the saved APN.
"""
import os, sys, tempfile, hashlib
from pathlib import Path
BASE = Path('/usr/local/lib/l850-spat51/backend.py')
BACKUP = Path('/var/lib/l850-spat51/backend-v2.backup')
OLD = '0df21df8104f7b19a07b4f3336eb8c5d58a7f24d4aadaf4c19b84df6e93cde85'
NEW = '1adf58918a914c19b049e0f3fe2c7bd355cb8d31fc46c7cd61167155834e9a12'
PATCH = r"""def running():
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
            raise Fail('Modem beschäftigt. Bitte l850ctl status prüfen.')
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
    step = 'SPAT gestartet'
    error = None
    markers = (
        ('UtaMsSmsInit','Modeminitialisierung'),
        ('UtaMsSimOpenReq','SIM-Zugriff'),
        ('UtaMsCallPsAttachApnConfigReq','APN-Konfiguration'),
        ('UtaMsNetAttachReq','Netzanmeldung'),
        ('Attach failed - waiting','Warten auf Netzanmeldung'),
        ('Attach failed again','Netzanmeldung fehlgeschlagen'),
        ("IP address couldn't be fetched",'Warten auf IP-Adresse'),
        ('IP address:','IP-Adresse vom Modem gemeldet'),
        ('UtaMsCallPsConnectReq','Datensitzung'),
        ('UtaRPCPsConnectToDatachannelReq','Datenkanal'),
        ('UtaRPCPSConnectSetupReq','Einrichtung des Datenkanals'))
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

def connect(argv,name):
    import signal, time
    from datetime import datetime
    started=time.monotonic()
    report={'started':datetime.now().astimezone().isoformat(timespec='seconds'),
            'profile':name,'phase':'Start','timeout':False}
    record(report)
    proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,cwd='/',start_new_session=True,
        env={'PATH':'/usr/bin:/bin','HOME':'/root','LANG':'C.UTF-8',
             'PYTHONUNBUFFERED':'1','PYTHONDONTWRITEBYTECODE':'1'})
    try:
        raw,_=proc.communicate(timeout=115)
    except subprocess.TimeoutExpired:
        report['timeout']=True
        try:
            os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
        raw,_=proc.communicate()
    phase,problem=classify(raw.decode('utf-8','replace'))
    report.update(phase=phase,problem=problem,exit_code=proc.returncode,
                  seconds=round(time.monotonic()-started,1))
    record(report)
    if report['timeout']:
        raise Fail('Zeitlimit erreicht. Letzter Hinweis: '+phase)
    if problem or phase=='Netzanmeldung fehlgeschlagen':
        raise Fail('SPAT: '+phase+' / '+(problem or 'Attach fehlgeschlagen'))
    return proc

def command(args):
    if args==['profiles']:
        return config()
    if args==['last']:
        return {'last':last()}
    if len(args)==4 and args[0]=='save':
        # The switch task already has a snapshot. Replace only the next profile.
        with (ROOT/'profile.lock').open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            cfg=config()
            save(cfg,*args[1:])
            return cfg
    if args not in (['status'],['radio'],['probe'],['on'],['off']):
        raise Fail('Unbekannter Befehl.')
    if args==['status'] or (args==['radio'] and running()):
        cfg=config()
        name=cfg['profile']
        return dict(state(),profile=name,apn=cfg['apns'][name],interval=cfg['interval'],
                    busy=running(),last=last())
    with lock(args[0]):
        cfg=config()
        s = state()
        name = cfg['profile']
        apn = cfg['apns'][name]
        if args in (['on'],['off']):
            if not s['ready']:
                raise Fail('SPAT, wwan0 oder RPC fehlt.')
            if args == ['off']:
                if call([IP,'link','set','dev','wwan0','down']).returncode:
                    raise Fail('Trennen fehlgeschlagen.')
            elif s['up'] and not s['ip']:
                raise Fail('wwan0 ist bereits oben, aber ohne IP. Zuerst l850ctl off ausführen.')
            elif not s['up']:
                if name == 'SPAT':
                    argv = ['/usr/bin/lte','up']
                else:
                    if not validate(apn):
                        raise Fail('APN prüfen.')
                    argv = ['/usr/bin/python3','-E','-s','-B',str(RPC/'open_xdatachannel.py'),'-a',apn]
                # SPAT can exit 1 even after setting up the data channel.
                proc = connect(argv,name)
                current = state()
                if proc.returncode not in (0,1) or not current['ip']:
                    raise Fail('Keine bestätigte IP-Konfiguration. Profil, SIM und Empfang prüfen.')
            s = state()
        s.update(profile=name,apn=apn,interval=cfg['interval'])
        if s['ready'] and (args == ['probe'] or (args == ['radio'] and s['up'] and s['ip'])):
            try:
                proc = call(['/usr/bin/python3','-I','-B','/usr/local/lib/l850-spat51/radio.py'],8)
                s.update(json.loads(proc.stdout))
            except (subprocess.TimeoutExpired, ValueError, OSError):
                s['radio_error'] = True
        if args == ['on']:
            s['last'] = last()
        return s

"""

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verified_patch(raw):
    if digest(raw)!=OLD:
        raise SystemExit('Abbruch. Installierte Datei ist nicht das erwartete Original v2.')
    result=raw[:raw.index(b'@contextmanager')]+PATCH.encode()+raw[raw.index(b'def handle('):]
    if digest(result)!=NEW:
        raise SystemExit('Prüfsumme der Änderung stimmt nicht.')
    compile(result,str(BASE),'exec')
    return result

def put(path,data,mode):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fchmod(f.fileno(),mode)
            os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)

def update(rollback):
    if BASE.is_symlink() or not BASE.is_file() or BACKUP.is_symlink():
        raise SystemExit('Bitte die v2-Installation prüfen.')
    old=BASE.read_bytes()
    if rollback:
        saved=BACKUP.read_bytes()
        if digest(saved)!=OLD or digest(old)!=NEW:
            raise SystemExit('Unerwartete Version. Keine Änderung.')
        put(BASE,saved,0o644)
        print('Original v2 wiederhergestellt.')
        return
    if digest(old)==NEW:
        print('Diagnose bereits installiert.')
        return
    data=verified_patch(old)
    if not BACKUP.parent.is_dir():
        raise SystemExit('Bitte zuerst l850ctl status aufrufen.')
    if BACKUP.exists() and digest(BACKUP.read_bytes())!=OLD:
        raise SystemExit('Fremde Sicherung vorhanden. Keine Änderung.')
    if not BACKUP.exists():
        put(BACKUP,old,0o600)
    put(BASE,data,0o644)
    print('Diagnose aktiv ab der nächsten Anfrage. Kein Neustart nötig.')
    print('l850ctl status   |   l850ctl probe   |   l850ctl last')

if __name__=='__main__':
    if os.geteuid()!=0 or sys.argv[1:] not in ([],['--rollback']):
        raise SystemExit('Aufruf: sudo /usr/bin/python3 -I L850-Diagnose.py [--rollback]')
    update(bool(sys.argv[1:]))
