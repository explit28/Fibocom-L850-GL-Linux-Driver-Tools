# SPDX-License-Identifier: GPL-3.0-or-later
# Adapted from Michael Ruck's fibocom-l850-gnome-lte bin/fibocom-l850-status
# https://github.com/michaelruck/fibocom-l850-gnome-lte
# SPAT-only. Run as a separate process with an external timeout.
import sys, json, signal as _sig, contextlib, io

def rpc_dir():
    return '/usr/lib/xmm7360-pci-spat/rpc'

def operator_name(mcc, mnc):
    return {(262,1): 'Telekom.de',(262,2): 'Vodafone DE',(262,3): 'o2 DE',
            (262,7): 'o2 DE',(268,6): 'MEO'}.get((mcc,mnc))

def bars_from_rsrp(dbm):
    if dbm is None:        return 0
    if dbm >= -85:         return 4
    if dbm >= -95:         return 3
    if dbm >= -105:        return 2
    if dbm >= -115:        return 1
    return 0


def query_modem():
    out = {}
    sys.path.insert(0, rpc_dir())
    import rpc
    _sig.alarm(6)
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink):
        r = rpc.XMMRPC(['/dev/xmm0/rpc'])
        resp = r.execute('UtaMsNetGetExtendedRadioSignalInfoReq', is_async=True)
        c = resp['content']
        if len(c) >= 7:
            # Last 7 fields: [_, RAT, RSRQ, RSRP_LEV, EARFCN, RSSI, _]
            tail = c[-7:]
            rsrp_lev = tail[3]; earfcn = tail[4]
            if isinstance(rsrp_lev, int) and 0 < rsrp_lev < 98:
                out['rsrp_dbm'] = rsrp_lev - 141
            if isinstance(earfcn, int) and 0 < earfcn < 70000:
                # A valid E-UTRA ARFCN implies LTE; the RAT field position is
                # unstable in this variable-length response, so derive it here.
                out['earfcn'] = earfcn
                out['rat'] = 'LTE'
        try:
            reg = r.execute('CsiMsNetGetRegistrationInfoReq', is_async=True)
            rc = reg['content']
            # The registration info embeds the MNC immediately *before* the MCC
            # (e.g. ... <MNC> <MCC=232> ...), and may list several PLMNs (the
            # serving network plus neighbours/equivalents). Collect all
            # plausible (MCC, MNC) pairs, then prefer a match from
            # the built-in table; otherwise fall back to the first candidate.
            cands = []
            for i in range(1, len(rc)):
                mcc, mnc = rc[i], rc[i - 1]
                if (isinstance(mcc, int) and 200 <= mcc <= 799 and
                        isinstance(mnc, int) and 0 <= mnc <= 999):
                    if (mcc, mnc) not in cands:
                        cands.append((mcc, mnc))
            chosen = None
            for mcc, mnc in cands:
                name = operator_name(mcc, mnc)
                if name:
                    chosen = (mcc, mnc, name)
                    break
            if chosen is None and cands:
                mcc, mnc = cands[0]
                chosen = (mcc, mnc, '%d/%02d' % (mcc, mnc))
            if chosen:
                out['mcc'], out['mnc'], out['operator'] = chosen
        except Exception:
            pass
    _sig.alarm(0)
    return out



if __name__ == '__main__':
    try:
        out = query_modem()
        if 'rsrp_dbm' in out:
            out['bars'] = bars_from_rsrp(out['rsrp_dbm'])
        print(json.dumps(out))
    except Exception:
        print(json.dumps({'radio_error': True}))

