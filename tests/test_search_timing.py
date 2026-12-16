from types import SimpleNamespace as NS
from unittest.mock import patch
from mapping_rbnx import localizers


def test_scan_anchor_is_captured_before_cpu_search():
    events=[]
    scan=NS(header=NS(frame_id='laser',stamp=object()))
    match=NS()
    matcher=NS(global_scan_match=lambda *a,**k: events.append('search') or match)
    with patch.object(localizers,'_global_match_module',return_value=matcher), patch.object(localizers,'_next_scan',return_value=scan), patch.object(localizers,'sensor_offset_xy',return_value=(0.,0.)):
        result,_=localizers.match_statically(None,object(),on_scan=lambda msg: events.append('anchor'))
    assert events==['anchor','search']
    assert result.scan_stamp is scan.header.stamp

