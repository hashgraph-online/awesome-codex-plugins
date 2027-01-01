"""Local ActivityWatch API access."""

import datetime as dt
import http.client
import json
import re
import urllib.parse

from .intervals import parse_time

API = "http://127.0.0.1:5600/api/0"


class ActivityWatchUnavailable(RuntimeError):
    """Raised when required local ActivityWatch data cannot be retrieved."""


def _latest_bucket_id(buckets, bucket_type):
    if not isinstance(buckets, dict):
        raise ActivityWatchUnavailable(
            "ActivityWatch returned an invalid bucket payload"
        )
    candidates = [
        (bucket_id, bucket)
        for bucket_id, bucket in (buckets or {}).items()
        if isinstance(bucket, dict) and bucket.get("type") == bucket_type
    ]
    if not candidates:
        raise ActivityWatchUnavailable(
            f"required ActivityWatch bucket is missing: {bucket_type}"
        )
    return max(candidates, key=lambda item: _updated(item[1]))[0]


def get_json(path, api=API, *, timeout=30):
    """A direct loopback socket, no environment proxies or automatic redirects."""
    if api != API or not (
        path in ("/info", "/buckets/")
        or re.fullmatch(r"/buckets/[A-Za-z0-9_.%~-]+/events[?]start=[0-9T%ABCDEF.-]+&end=[0-9T%ABCDEF.-]+", path)
        and urllib.parse.unquote(path.split("/")[2]) not in (".", "..")
        and not re.search(r"%2f|%5c|%25", path, re.IGNORECASE)
    ):
        raise ValueError("Unsupported ActivityWatch endpoint")
    client = http.client.HTTPConnection("127.0.0.1", 5600, timeout=timeout)
    try:
        client.request("GET", "/api/0" + path)
        response = client.getresponse()
        if response.status != 200:
            raise OSError("Local ActivityWatch request refused")
        return json.load(response)
    except http.client.HTTPException:
        raise OSError("Invalid local ActivityWatch response") from None
    finally:
        client.close()


def _updated(meta):
    try:
        stamp = parse_time(meta.get("last_updated") or "")
        if stamp.tzinfo:
            return stamp.timestamp()
    except (ValueError, AttributeError, OverflowError):
        pass
    return float("-inf")


def sources(buckets, host, old_hosts, warnings, now):
    selected = []
    for kind in ("currentwindow", "afkstatus"):
        latest = _latest_bucket_id(buckets, kind)
        candidates = {
            k: v
            for k, v in buckets.items()
            if isinstance(v, dict) and v.get("type") == kind
        }
        current = [
            k for k, v in candidates.items() if host and v.get("hostname") == host
        ]
        if not current and any(
            v.get("hostname") in old_hosts for v in candidates.values()
        ):
            warnings.append(f"{kind} 当前设备数据源缺失，仅查指定旧主机")
            selected.append(
                [k for k, v in candidates.items() if v.get("hostname") in old_hosts]
            )
            continue
        if not current:
            if host and candidates[latest].get("hostname"):
                raise ActivityWatchUnavailable("当前设备缺少监测数据源")
            current = [latest]
            warnings.append("无法确认设备身份，仅使用最近的数据源")
        if len(current) > 1:
            warnings.append(f"{kind} 存在多个当前数据源，已合并重叠区间")
        age = now - max(_updated(candidates[k]) for k in current)
        if age > 600 or age < -120:
            warnings.append(f"{kind} 当前更新时间异常，请检查监测器和时钟")
        selected.append(
            current
            + [
                k
                for k, v in candidates.items()
                if k not in current and v.get("hostname") in old_hosts
            ]
        )
        if len(selected[-1]) < len(candidates):
            warnings.append(f"{kind} 未合并其他设备或未指定的旧主机")
    return selected


def fetch_events(start, end, api=API, *, warnings=None, old_hosts=()):
    query = urllib.parse.urlencode(
        {
            "start": start.astimezone(dt.timezone.utc).isoformat(),
            "end": end.astimezone(dt.timezone.utc).isoformat(),
        }
    )
    try:
        buckets = get_json("/buckets/", api)
        if warnings is None:
            ids = [
                [_latest_bucket_id(buckets, k)] for k in ("currentwindow", "afkstatus")
            ]
        else:
            info = get_json("/info", api)
            ids = sources(
                buckets,
                info.get("hostname"),
                old_hosts,
                warnings,
                dt.datetime.now(dt.timezone.utc).timestamp(),
            )
        result = []
        for group in ids:
            events = []
            for key in group:
                batch = get_json(
                    f"/buckets/{urllib.parse.quote(key, safe='')}/events?{query}", api
                )
                if not isinstance(batch, list):
                    raise ActivityWatchUnavailable("Invalid ActivityWatch events")
                events.extend(batch)
            result.append(events)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise ActivityWatchUnavailable("ActivityWatch local API unavailable") from error
    if not all(result):
        if warnings is None:
            raise ActivityWatchUnavailable(
                "ActivityWatch returned no events for the requested range"
            )
        warnings.append("该时段窗口或状态记录缺失")
    return tuple(result)
