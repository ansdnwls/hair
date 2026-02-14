import base64
from typing import Any

import httpx

from ..config import settings
from .grid import make_mock_grid


def _build_auth_headers() -> dict[str, str]:
    api_key = settings.get_ai_provider_api_key()
    if not api_key:
        raise RuntimeError('live_provider_missing_api_key')
    if not settings.AI_PROVIDER_BASE_URL:
        raise RuntimeError('live_provider_missing_base_url')
    token = api_key
    prefix = settings.AI_PROVIDER_AUTH_PREFIX.strip()
    auth_value = f'{prefix} {token}'.strip() if prefix else token
    return {
        settings.AI_PROVIDER_AUTH_HEADER: auth_value,
        'Content-Type': 'application/json',
    }


def _post_provider(endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    base = settings.AI_PROVIDER_BASE_URL.rstrip('/')
    path = endpoint if endpoint.startswith('/') else f'/{endpoint}'
    url = f'{base}{path}'
    headers = _build_auth_headers()

    try:
        with httpx.Client(timeout=settings.AI_PROVIDER_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as exc:
        request_id = exc.response.headers.get('x-request-id') or exc.response.headers.get('request-id')
        suffix = f':request_id={request_id}' if request_id else ''
        raise RuntimeError(f'live_provider_http_{exc.response.status_code}{suffix}') from exc
    except Exception as exc:
        raise RuntimeError(f'live_provider_request_failed:{exc}') from exc


def _extract_image_bytes(data: dict[str, Any]) -> bytes:
    # Common URL fields
    for key in ('image_url', 'url', 'result_url'):
        value = data.get(key)
        if isinstance(value, str) and value:
            return _download_image(value)

    # Common direct base64 fields
    for key in ('image_base64', 'image_b64', 'b64_json'):
        value = data.get(key)
        if isinstance(value, str) and value:
            return base64.b64decode(value)

    # Common nested list forms: {data:[{url|b64_json|image_base64:...}]}
    items = data.get('data')
    if isinstance(items, list) and items:
        first = items[0] if isinstance(items[0], dict) else None
        if first:
            for key in ('url', 'image_url'):
                value = first.get(key)
                if isinstance(value, str) and value:
                    return _download_image(value)
            for key in ('b64_json', 'image_base64', 'image_b64'):
                value = first.get(key)
                if isinstance(value, str) and value:
                    return base64.b64decode(value)

    raise RuntimeError('live_provider_invalid_response_no_image')


def _download_image(url: str) -> bytes:
    try:
        with httpx.Client(timeout=settings.AI_PROVIDER_TIMEOUT_SECONDS) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.content
    except Exception as exc:
        raise RuntimeError(f'live_provider_image_download_failed:{exc}') from exc


def _call_live_hair(prompt: str, input_image_url: str) -> bytes:
    payload = {
        'task': 'hair_grid',
        'prompt': prompt,
        'input_image_url': input_image_url,
        'grid': {'rows': 5, 'cols': 4, 'total': 20},
    }
    res = _post_provider(settings.AI_PROVIDER_HAIR_ENDPOINT, payload)
    return _extract_image_bytes(res)


def _call_live_color(prompt: str, input_image_url: str, hairstyle_reference_url: str | None) -> bytes:
    payload = {
        'task': 'color_grid',
        'prompt': prompt,
        'input_image_url': input_image_url,
        'hairstyle_reference_url': hairstyle_reference_url,
        'grid': {'rows': 4, 'cols': 3, 'total': 12},
    }
    res = _post_provider(settings.AI_PROVIDER_COLOR_ENDPOINT, payload)
    return _extract_image_bytes(res)


def test_provider_connection() -> dict[str, Any]:
    if settings.AI_PROVIDER_MODE == 'mock':
        return {
            'ok': True,
            'mode': 'mock',
            'connected': True,
            'message': 'mock_mode_active',
        }

    headers = _build_auth_headers()
    base = settings.AI_PROVIDER_BASE_URL.rstrip('/')
    health_path = settings.AI_PROVIDER_HEALTH_ENDPOINT or '/'
    if not health_path.startswith('/'):
        health_path = f'/{health_path}'
    url = f'{base}{health_path}'

    try:
        with httpx.Client(timeout=min(settings.AI_PROVIDER_TIMEOUT_SECONDS, 20)) as client:
            resp = client.get(url, headers=headers)
        ok = 200 <= resp.status_code < 300
        return {
            'ok': ok,
            'mode': 'live',
            'connected': ok,
            'status_code': resp.status_code,
            'message': 'provider_health_ok' if ok else 'provider_health_not_ok',
        }
    except Exception as exc:
        return {
            'ok': False,
            'mode': 'live',
            'connected': False,
            'message': f'provider_health_failed:{exc.__class__.__name__}',
        }


def generate_hair_grid(prompt: str, input_image_url: str) -> bytes:
    if settings.AI_PROVIDER_MODE == 'mock':
        return make_mock_grid(5, 4, 'HAIR')
    return _call_live_hair(prompt, input_image_url)


def generate_color_grid(prompt: str, input_image_url: str, hairstyle_reference_url: str | None = None) -> bytes:
    if settings.AI_PROVIDER_MODE == 'mock':
        return make_mock_grid(4, 3, 'COLOR')
    return _call_live_color(prompt, input_image_url, hairstyle_reference_url)
