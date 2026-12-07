"""Checkpoint preview is independent of stale live grid/pose and needs consent."""
import io,json,threading,unittest,urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import Mock,patch
from PIL import Image
from mapping_rbnx import map_ops,webui
from test_checkpoint_restore_confirmation import preview_grid


class CheckpointRestoreHttpTests(unittest.TestCase):
    def setUp(self):
        from test_checkpoint_restore_confirmation import RestoreConfirmationTests
        self.f=RestoreConfirmationTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        stack=self.f.stack
        stack.enter_context(patch.object(webui,'_ensure_subscriptions'))
        stack.enter_context(patch.object(webui,'_webui_node',None))
        stack.enter_context(patch.object(webui,'_latest',{'grid':preview_grid(2,2)}))
        stack.enter_context(patch.object(map_ops,'get_mode_impl',return_value={'mode':'localization'}))
        self.f.session.status.return_value={'state':'idle','error':''}
        self.pose=stack.enter_context(patch.object(webui,'_live_pose_xytheta',return_value=(99.,99.,1.)))
        self.server=ThreadingHTTPServer(('127.0.0.1',0),webui._Handler)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.addCleanup(self.server.server_close);self.addCleanup(self.server.shutdown)
        self.url=f'http://127.0.0.1:{self.server.server_port}'

    def get(self,path):
        with urllib.request.urlopen(self.url+path,timeout=3) as r:return r.read()

    def post(self,path,body):
        request=urllib.request.Request(self.url+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request,timeout=3) as r:return json.load(r)

    def restore(self):return self.post('/api/checkpoints/restore',{'session_id':'a'*32,'checkpoint_id':'b'*32})

    def test_restore_shows_checkpoint_grid_without_old_pose_or_live_scan_overlay(self):
        self.assertTrue(self.restore()['ok'])
        for _ in range(2):
            state=json.loads(self.get('/api/state'))
            self.assertEqual((state['width'],state['height']),(4,3))
            self.assertEqual(state['checkpoint_restore']['state'],'waiting_for_position')
            self.assertNotIn('pose',state)
            self.assertEqual(state['localization']['phase'],'waiting_for_position')
        self.pose.assert_not_called();self.f.flow.start.assert_not_called()
        image=Image.open(io.BytesIO(self.get('/api/map.png')))
        self.assertEqual(image.size,(16,12))
        scan=json.loads(self.get('/api/range'))['scan']
        self.assertEqual(scan['pts'],[])
        self.assertIn('not verified',scan['why'])

    def test_confirm_post_requires_real_boolean_and_matching_restore_token(self):
        token=self.restore()['checkpoint_restore']['token']
        for body in [{'token':token},{'token':token,'position_confirmed':'true'},{'token':'old','position_confirmed':True}]:
            self.assertFalse(self.post('/api/checkpoints/restore/confirm',body)['ok'])
        self.f.flow.start.assert_not_called()
        with patch.object(map_ops,'_LocalizationBackend'):
            out=self.post('/api/checkpoints/restore/confirm',{'token':token,'position_confirmed':True})
        self.assertTrue(out['ok']);self.assertTrue(out['relocalizing'])
        self.f.flow.start.assert_called_once()

    def test_completed_restore_does_not_reuse_a_pose_from_before_confirmation(self):
        token=self.restore()['checkpoint_restore']['token']
        with patch.object(map_ops,'_LocalizationBackend'):
            self.assertTrue(map_ops.confirm_checkpoint_restore_impl(token,True)['ok'])
        self.f.live['mode']='mapping'
        confirmed=map_ops.checkpoint_restore_status_impl()['confirmed_at']
        webui._latest['pose_at']=confirmed-1.
        with patch.object(map_ops,'get_mode_impl',return_value={'mode':'mapping'}):
            self.assertNotIn('pose',json.loads(self.get('/api/state')))
            self.pose.assert_not_called()
            webui._latest['pose_at']=confirmed+1.
            self.pose.return_value=(.1,.2,.3)
            self.assertEqual(json.loads(self.get('/api/state'))['pose']['x'],.1)

    def test_checkpoint_scope_is_forwarded_by_http(self):
        with patch.object(map_ops,'list_checkpoints_impl',return_value={'ok':True,'checkpoints':[]}) as listing:
            self.get('/api/checkpoints')
            listing.assert_called_with('current')
            self.get('/api/checkpoints?scope=parent')
            listing.assert_called_with('parent')
            self.get('/api/checkpoints?scope=all')
            listing.assert_called_with('all')



