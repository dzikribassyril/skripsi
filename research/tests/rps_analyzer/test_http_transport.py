"""Mock HTTP transport checks without network access."""
import io
import json
import sys
from email.message import Message
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from rps_analyzer.model_adapter import ModelRuntimeError
from rps_analyzer.openai_compatible_adapter import _post_json


class Response(io.BytesIO):
    def __init__(self, data, content_type):
        super().__init__(data)
        self.headers = Message()
        self.headers['Content-Type'] = content_type


def main():
    def send(request, timeout):
        assert json.loads(request.data)['stream'] is False
        return Response(b'{"choices": []}', 'application/json')

    with patch('rps_analyzer.openai_compatible_adapter.urlopen', send):
        assert _post_json('http://localhost/test', {'stream': True}, None, 1) == {'choices': []}
    for body, content_type, expected in [(b'data: secret\n\n', 'text/event-stream', 'event stream'), (b'secret', 'text/html', 'not valid JSON')]:
        with patch('rps_analyzer.openai_compatible_adapter.urlopen', return_value=Response(body, content_type)):
            try:
                _post_json('http://localhost/test', {}, None, 1)
            except ModelRuntimeError as error:
                assert expected in str(error) and 'secret' not in str(error)
            else:
                raise AssertionError('invalid response accepted')
    print('HTTP transport checks passed')


if __name__ == '__main__':
    main()
