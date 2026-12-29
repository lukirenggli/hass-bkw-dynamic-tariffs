"""YAML smoke checks; not a real Home Assistant frontend/blueprint import."""
from pathlib import Path
import unittest
import yaml
ROOT=Path(__file__).resolve().parents[1]
class BlueprintLoader(yaml.SafeLoader): pass
BlueprintLoader.add_constructor('!input',lambda loader,node: {'input':loader.construct_scalar(node)})
class ExampleTests(unittest.TestCase):
    def test_dashboard_is_portable_and_has_fixed_axes(self):
        text=(ROOT/'examples/dashboard-apexcharts.yaml').read_text()
        d=yaml.safe_load(text);view=d['views'][0]
        self.assertNotIn('visible',view);self.assertNotIn('background',view)
        chart=view['sections'][0]['cards'][0]
        self.assertTrue(chart['section_mode'])
        self.assertEqual(chart['span']['offset'],'-12h')
        self.assertEqual(chart['graph_span'],'24h')
        self.assertEqual(chart['yaxis'][0]['min'],-.4)
        self.assertEqual(chart['yaxis'][0]['max'],.4)
        self.assertEqual(chart['apex_config']['annotations']['yaxis'][0]['y'],0)
    def test_blueprint_inputs_and_safe_trigger(self):
        d=yaml.load((ROOT/'blueprints/automation/negative-feed-in-alert.yaml').read_text(),Loader=BlueprintLoader)
        self.assertEqual(d['blueprint']['domain'],'automation')
        self.assertEqual(d['actions'],{'input':'notification_actions'})
        self.assertEqual(d['triggers'][0]['below'],0)
        self.assertEqual(d['mode'],'single')
        default=d['blueprint']['input']['notification_actions']['default'][0]
        self.assertEqual(default['action'],'persistent_notification.create')
