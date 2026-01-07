"""
Flux Image Generation Function

Text-to-image generation via Flux 2 Pro through Polza.ai provider.

Actions:
- generate: Start image generation (returns requestId)
- status: Check generation status and get result URL
- models: List available image models
"""

import json
import os
from typing import Optional

import requests


PROVIDER_BASE_URL = "https://api.polza.ai/api/v1"
DEFAULT_MODEL = "flux-2-pro"
DEFAULT_TIMEOUT = 60


def get_cors_headers() -> dict:
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, X-User-Id, X-Auth-Token",
        "Access-Control-Max-Age": "86400",
        "Content-Type": "application/json",
    }


def make_response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": get_cors_headers(),
        "body": json.dumps(body, ensure_ascii=False),
        "isBase64Encoded": False,
    }


def get_api_key() -> str:
    api_key = os.environ.get("POLZA_AI_API_KEY", "")
    if not api_key:
        raise ValueError("POLZA_AI_API_KEY not configured")
    return api_key


def make_request(endpoint: str, method: str = "POST", data: Optional[dict] = None) -> dict:
    api_key = get_api_key()
    url = f"{PROVIDER_BASE_URL}/{endpoint}"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    if method == "GET":
        response = requests.get(url, headers=headers, timeout=DEFAULT_TIMEOUT)
    else:
        response = requests.post(url, headers=headers, json=data, timeout=DEFAULT_TIMEOUT)

    if response.status_code == 201:
        return response.json()

    response.raise_for_status()
    return response.json()


def handle_generate(body: dict) -> dict:
    prompt = body.get("prompt", "").strip()
    if not prompt:
        return make_response(400, {"error": "prompt is required"})

    model = body.get("model", DEFAULT_MODEL)
    aspect_ratio = body.get("aspect_ratio", "1:1")
    resolution = body.get("resolution", "1K")

    valid_ratios = ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"]
    if aspect_ratio not in valid_ratios:
        return make_response(400, {"error": f"Invalid aspect_ratio. Valid: {', '.join(valid_ratios)}"})

    valid_resolutions = ["1K", "2K", "4K"]
    if resolution not in valid_resolutions:
        return make_response(400, {"error": f"Invalid resolution. Valid: {', '.join(valid_resolutions)}"})

    request_data = {
        "model": model,
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "resolution": resolution,
    }

    result = make_request("images/generations", data=request_data)

    request_id = result.get("requestId")
    if not request_id:
        return make_response(500, {"error": "No requestId in response"})

    return make_response(201, {
        "success": True,
        "requestId": request_id,
        "message": "Generation started",
    })


def handle_status(body: dict) -> dict:
    request_id = body.get("requestId", "")
    if not request_id:
        return make_response(400, {"error": "requestId is required"})

    result = make_request(f"images/{request_id}", method="GET")

    return make_response(200, {
        "success": True,
        "status": result.get("status", "unknown"),
        "imageUrl": result.get("imageUrl"),
        "error": result.get("error"),
    })


def handle_models(body: dict) -> dict:
    models = [
        {"id": "flux-2-pro", "name": "Flux 2 Pro", "description": "High quality image generation"},
        {"id": "flux-pro", "name": "Flux Pro", "description": "Fast image generation"},
        {"id": "gemini-3-pro-image-preview", "name": "Gemini 3 Pro Image", "description": "Google image generation"},
    ]

    return make_response(200, {
        "success": True,
        "models": models,
        "provider": "polza.ai",
    })


def handler(event: dict, context) -> dict:
    '''API для генерации изображений через Flux 2 Pro (Polza.ai)'''
    method = event.get("httpMethod", "GET")

    if method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": get_cors_headers(),
            "body": "",
            "isBase64Encoded": False,
        }

    params = event.get("queryStringParameters") or {}
    action = params.get("action", "")

    if not action:
        return make_response(400, {"error": "action parameter is required"})

    body = {}
    if method == "POST":
        raw_body = event.get("body", "{}")
        if raw_body:
            body = json.loads(raw_body)
    elif method == "GET":
        body = params

    if action == "generate":
        return handle_generate(body)
    elif action == "status":
        return handle_status(body)
    elif action == "models":
        return handle_models(body)

    return make_response(400, {"error": f"Unknown action: {action}"})
