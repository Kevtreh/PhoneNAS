"""Adaptateurs fermés : diagnostic utile sans URI, identité, adresse ni message brut."""

import re
from datetime import UTC, datetime

HTTP = re.compile(
    r"^\S{1,256} \S{1,256} \S{1,256} \[([^\]]{1,40})\] "
    r'"(GET|HEAD|POST|PUT|DELETE|PATCH|OPTIONS|CONNECT|TRACE) [^"\s]{1,4096} '
    r'HTTP/(?:1\.[01]|2(?:\.0)?|3(?:\.0)?)" ([1-5][0-9]{2}) ([0-9]{1,12}|-)'
    r'(?: "[^"\r\n]{0,2048}" "[^"\r\n]{0,2048}")?$'
)
SSH = re.compile(
    r"^([0-9T:.+Z-]{20,35}) \S{1,256} sshd\[[0-9]{1,10}\]: (Accepted|Failed) "
    r"(?:password|publickey) for (?:invalid user )?\S{1,256} from \S{1,256} "
    r"port [0-9]{1,5} ssh2(?:[: ].{0,2048})?$"
)
RUNIT = re.compile(
    r"^(run|down): [^:\r\n]{1,128}: (?:\(pid ([0-9]{1,10})\) )?([0-9]{1,12})s"
    r"(?:, (?:normally up|normally down|want up|want down))?$"
)
MONTHS = {
    name: index
    for index, name in enumerate(
        ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1
    )
}


def timestamp(text: str) -> str:
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError("Timezone obligatoire")
    return value.astimezone(UTC).isoformat()


def parse(line: bytes, format_name: str) -> dict[str, str] | None:
    try:
        text = line.decode("utf-8", errors="strict")
        if format_name == "http-common":
            match = HTTP.fullmatch(text)
            if not match:
                return None
            raw_date, method, code, size = match.groups()
            # Mois anglais sans dépendance à la locale du système.
            day, month, rest = raw_date.split("/", 2)
            value = datetime.strptime(day + f"/{MONTHS[month]:02d}/" + rest, "%d/%m/%Y:%H:%M:%S %z")
            status = int(code)
            return {
                "ts": value.astimezone(UTC).isoformat(),
                "level": "ERROR" if status >= 500 else "WARNING" if status >= 400 else "INFO",
                "action": "http.request",
                "status": "failed" if status >= 400 else "ok",
                "message": f"{method} — HTTP {code} — {size if size != '-' else 'inconnu'} octets",
            }
        if format_name == "sshd":
            match = SSH.fullmatch(text)
            if not match:
                return None
            ts, outcome = match.groups()
            accepted = outcome == "Accepted"
            return {
                "ts": timestamp(ts),
                "level": "INFO" if accepted else "WARNING",
                "action": "ssh.auth",
                "status": "ok" if accepted else "denied",
                "message": "Authentification SSH acceptée"
                if accepted
                else "Authentification SSH refusée",
            }
        if format_name == "runit-status":
            ts = "non fourni"
            if " " in text and text.split(" ", 1)[0] not in {"run:", "down:"}:
                prefix, text = text.split(" ", 1)
                ts = timestamp(prefix)
            match = RUNIT.fullmatch(text)
            if not match:
                return None
            state, pid, seconds = match.groups()
            return {
                "ts": ts,
                "level": "INFO" if state == "run" else "WARNING",
                "action": "service.state",
                "status": "ok" if state == "run" else "failed",
                "message": (
                    f"Service {'actif' if state == 'run' else 'arrêté'} — "
                    f"PID {pid or 'absent'} — {seconds} s"
                ),
            }
    except (ValueError, KeyError, UnicodeError, OverflowError):
        return None
    return None
