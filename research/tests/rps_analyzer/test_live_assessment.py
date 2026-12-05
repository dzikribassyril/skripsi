"""Synthetic assessment checks; no network or real RPS data."""
import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from rps_analyzer.run_store import RunStore
from rps_analyzer.storage import SnapshotStore


def main():
    payload = json.loads((ROOT / 'data/fixtures/rps-perancangan-basis-data.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory) / 'test.sqlite'
        revision = SnapshotStore(db).save(payload)
        store = RunStore(db)
        entered, release = threading.Event(), threading.Event()

        class Adapter:
            model = 'mock'
            calls = 0
            def generate_json(self, task, data, config=None):
                self.calls += 1
                entered.set()
                assert release.wait(5)
                raise ValueError('synthetic failure')

        adapter = Adapter()
        run_id = store.register(revision, adapter)
        try:
            store.register(revision, adapter)
            raise AssertionError('duplicate registration accepted')
        except ValueError:
            pass
        thread = threading.Thread(target=store.execute, args=(revision, adapter), kwargs={'authorized': True, 'run_id': run_id, 'registered': True})
        thread.start()
        assert entered.wait(5)
        store.request_cancel(run_id)
        release.set()
        thread.join(5)
        assert not thread.is_alive()
        run = store.get_run(run_id)
        assert adapter.calls == 1 and run['status'] == 'CANCELLED'
        assert run['items'][0]['attempts'] == 1

    from streamlit.testing.v1 import AppTest
    app = AppTest.from_string("import streamlit as st\nst.write('Hasil sementara dari item yang sudah selesai.')\nst.button('Batalkan setelah item aktif')")
    app.run()
    assert not app.exception and app.button[0].label == 'Batalkan setelah item aktif'


if __name__ == '__main__':
    main()
