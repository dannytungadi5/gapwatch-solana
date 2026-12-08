import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pipeline'))

# load_key is importable without running the fetch loop: read the function only
import importlib.util
spec = importlib.util.spec_from_file_location('fetch_av', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pipeline', 'fetch_av.py'))

src = open(spec.origin).read()
head = src.split('KEY=load_key()')[0]  # stop before module-level execution
ns = {'__file__': spec.origin}
exec(compile(head, 'fetch_av', 'exec'), ns)
load_key = ns['load_key']

class TestLoadKey(unittest.TestCase):
    def test_env_var(self):
        self.assertEqual(load_key(env_var='abcDEF123', argv=['x'], env_path='/nonexistent'), 'abcDEF123')
    def test_env_var_whitespace_only_falls_through(self):
        with tempfile.NamedTemporaryFile('w', delete=False) as f: f.write('KEYFILEKEY99'); path = f.name
        self.assertEqual(load_key(env_var='   ', argv=['x', path], env_path='/nonexistent'), 'KEYFILEKEY99')
    def test_keyfile(self):
        with tempfile.NamedTemporaryFile('w', delete=False) as f: f.write('  KEYFILEKEY99\n'); path = f.name
        self.assertEqual(load_key(env_var=None, argv=['x', path], env_path='/nonexistent'), 'KEYFILEKEY99')
    def test_dotenv(self):
        with tempfile.NamedTemporaryFile('w', delete=False) as f: f.write('ALPHAVANTAGE_API_KEY=ENVKEY12345\n'); path = f.name
        self.assertEqual(load_key(env_var=None, argv=['x'], env_path=path), 'ENVKEY12345')
    def test_missing(self):
        with self.assertRaises(SystemExit): load_key(env_var=None, argv=['x'], env_path='/nonexistent')
    def test_whitespace_only_everywhere(self):
        with tempfile.NamedTemporaryFile('w', delete=False) as f: f.write('   \n'); path = f.name
        with self.assertRaises(SystemExit): load_key(env_var='  ', argv=['x', path], env_path='/nonexistent')
    def test_bad_format_rejected(self):
        with self.assertRaises(SystemExit): load_key(env_var='bad key! with spaces', argv=['x'], env_path='/nonexistent')
    def test_short_rejected(self):
        with self.assertRaises(SystemExit): load_key(env_var='ab1', argv=['x'], env_path='/nonexistent')

if __name__ == '__main__': unittest.main()
