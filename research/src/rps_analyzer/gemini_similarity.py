"""Experimental Gemini embedding similarity; not the Layer 3 LLM method."""
from __future__ import annotations

import json
import math
import os
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .layer3 import COMPONENTS, plan

MODEL = "gemini-embedding-2"
MAX_ITEMS = 100
MAX_TEXT_BYTES = 20_000


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def compare(left, right, *, authorized=False, transport=None):
    if authorized is not True:
        raise ValueError("Explicit consent is required")
    preview = plan(left, right)
    items = [(side, component, item) for component in COMPONENTS
             if preview['items_a'][component] and preview['items_b'][component]
             for side, source in (('a', preview['items_a']), ('b', preview['items_b']))
             for item in source[component]]
    if not items:
        raise ValueError("No same-type items to compare")
    if len(items) > MAX_ITEMS or any(len(item['text'].encode('utf-8')) > MAX_TEXT_BYTES for _, _, item in items):
        raise ValueError("Embedding request limit exceeded")
    key = os.getenv('GEMINI_API_KEY', '').strip()
    if not key:
        raise ValueError("GEMINI_API_KEY is not configured")
    body = {'requests': [{'model': f'models/{MODEL}', 'content': {'parts': [
        {'text': 'task: sentence similarity | query: ' + item['text']}]}} for _, _, item in items]}
    request = Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:batchEmbedContents',
                      data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                      headers={'Content-Type': 'application/json', 'x-goog-api-key': key}, method='POST')
    try:
        with (transport or build_opener(_NoRedirect()).open)(request, timeout=60) as response:
            payload = json.load(response)
        embeddings = payload['embeddings']
        if not isinstance(embeddings, list) or len(embeddings) != len(items):
            raise ValueError('Invalid embedding count')
        vectors = []
        for embedding in embeddings:
            values = embedding['values']
            if not isinstance(values, list) or not values or any(isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v) for v in values):
                raise ValueError('Invalid embedding vector')
            norm = math.hypot(*values)
            if not math.isfinite(norm) or norm == 0:
                raise ValueError('Invalid embedding norm')
            vectors.append([v / norm for v in values])
        if len({len(v) for v in vectors}) != 1:
            raise ValueError('Inconsistent embedding dimensions')
    except (HTTPError, URLError, TimeoutError, OSError, KeyError, TypeError, json.JSONDecodeError, ValueError) as error:
        raise RuntimeError('Gemini embedding request or response failed') from error
    groups = {component: {'a': [], 'b': []} for component in COMPONENTS}
    for (side, component, item), vector in zip(items, vectors):
        groups[component][side].append((item, vector))
    rows = [{'component': component, 'left_id': a['id'], 'right_id': b['id'],
             'left_text': a['text'], 'right_text': b['text'],
             'cosine_similarity': math.fsum(x*y for x, y in zip(va, vb))}
            for component in COMPONENTS for a, va in groups[component]['a']
            for b, vb in groups[component]['b']]
    return {'method': 'experimental_semantic_similarity', 'model_requested': MODEL,
            'model_revision': None, 'model_revision_note': 'API response does not identify a model revision',
            'dimensions': len(vectors[0]), 'input_format': 'task: sentence similarity | query: {text}',
            'pairs': rows}
