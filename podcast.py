"""Public-only podcast records; no production scripts or Keeper material."""
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit
import re
import yaml

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ART = re.compile(r"assets/uploads/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._ -]+\.(?:jpg|jpeg|png|webp)", re.I)
AUDIO = re.compile(r"assets/uploads/podcast/[A-Za-z0-9._ -]+\.(?:mp3|m4a|ogg|opus|wav)", re.I)
SERIES = {"history": "The History of Avalor", "portraits": "Portraits", "specials": "Specials"}

class EpisodeLoader(yaml.SafeLoader):
    """Keep YAML 1.1 sexagesimal scalars as text in podcast records."""

    def resolve(self, kind, value, implicit):
        tag = super().resolve(kind, value, implicit)
        # Pages CMS emits unquoted runtimes such as 26:21. Preserve the
        # original spelling so the runtime validator can reject bad formats.
        if kind is yaml.ScalarNode and tag == "tag:yaml.org,2002:int" and ":" in value:
            return "tag:yaml.org,2002:str"
        return tag


def required(record, key, label):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: missing {key}")
    return value.strip()

def optional_text(record, key, label):
    value = record.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{label}: {key} must be text")
    return value.strip()

def local_asset(root, value, pattern, label):
    value = value.strip().lstrip("/")
    # CMS may preserve spaces in approved filenames. Keep path validation on
    # the literal filesystem path; templates URL-encode it only when rendering.
    if (not pattern.fullmatch(value) or ".." in Path(value).parts
            or not (root/value).resolve().is_relative_to((root/"assets/uploads").resolve())
            or not (root/value).is_file()):
        raise ValueError(f"{label}: must reference an existing approved public asset")
    return value

def cover_fields(root, record, label):
    if not record.get("cover"):
        return {"cover": "", "cover_alt": ""}
    cover = local_asset(root, required(record, "cover", label), ART, label)
    return {"cover": cover, "cover_alt": required(record, "cover_alt", label)}

VOLUME_TITLE = re.compile(r"^Volume\s+([1-9][0-9]*):\s*(.+?)\s+[-–—]\s+(.+)$", re.I)

VOLUME_PREFIX = re.compile(r"^Volume\s+([1-9][0-9]*)\s*:\s*(.*)$", re.I)

def volume_fields(row, title, ident):
    """Explicit CMS fields take precedence; older releases retain their URLs."""
    raw_number = row.get("volume_number")
    volume_title = optional_text(row, "volume_title", ident)
    short_title = optional_text(row, "episode_title", ident)
    legacy = VOLUME_TITLE.fullmatch(title)
    if raw_number in (None, "") and not volume_title:
        number = int(legacy.group(1)) if legacy else None
        volume_title = legacy.group(2) if legacy else ""
    else:
        if type(raw_number) is not int or raw_number < 1 or not volume_title:
            raise ValueError(f"{ident}: provide a positive volume number and volume title together")
        number = raw_number
        # CMS editors may paste the full volume heading into the title field.
        # Accept the redundant prefix only when it agrees with the volume number.
        prefix = VOLUME_PREFIX.fullmatch(volume_title)
        if prefix:
            if int(prefix.group(1)) != number or not prefix.group(2).strip():
                raise ValueError(f"{ident}: volume title prefix must match the volume number")
            volume_title = prefix.group(2).strip()
    return {"volume_number": number, "volume_title": volume_title,
            "episode_title": short_title or (legacy.group(3) if legacy else title)}

def group_podcast(episodes):
    groups = {}
    for episode in episodes:
        key = (episode["series"], episode["volume_number"])
        group = groups.setdefault(key, {
            "series": episode["series"], "series_label": episode["series_label"],
            "volume_number": episode["volume_number"],
            "title": episode["volume_title"] or episode["series_label"],
            "episodes": [],
        })
        if group["title"] != (episode["volume_title"] or episode["series_label"]):
            raise ValueError(f"{episode['id']}: inconsistent title for this series volume")
        group["episodes"].append(episode)
    result = sorted(groups.values(), key=lambda group:
                    (list(SERIES).index(group["series"]), group["volume_number"] or 0))
    for group in result:
        group["episodes"].sort(key=lambda item: (item["number"] or 0, item["date"], item["id"]))
        artwork = next((item for item in group["episodes"] if item["cover"]), group["episodes"][0])
        group.update(cover=artwork["cover"], cover_alt=artwork["cover_alt"])
    return result

def load_podcast(root, by_slug):
    show = yaml.safe_load((root/"data/podcast.yml").read_text(encoding="utf-8"))
    if not isinstance(show, dict):
        raise ValueError("Podcast settings must be a YAML mapping")
    show = {"title": required(show, "title", "Podcast settings"),
            "description": required(show, "description", "Podcast settings"),
            **cover_fields(root, show, "Podcast cover")}
    episodes = []
    seen_numbers = set()
    for path in sorted((root/"content/podcast").glob("*.yml")):
        row = yaml.load(path.read_text(encoding="utf-8"), Loader=EpisodeLoader)
        if not isinstance(row, dict):
            raise ValueError(f"{path}: expected a mapping")
        if row.get("published") is not True:
            continue
        ident = required(row, "id", path)
        if not SLUG.fullmatch(ident) or ident != path.stem:
            raise ValueError(f"{path}: invalid episode ID")
        title = required(row, "title", ident)
        summary = required(row, "summary", ident)
        share_title = optional_text(row, "share_title", ident)
        share_description = optional_text(row, "share_description", ident) or summary
        series = required(row, "series", ident)
        if series not in SERIES:
            raise ValueError(f"{ident}: unknown series")
        number = row.get("number")
        if number not in (None, "") or series == "history":
            if type(number) is not int or number < 1 or (series, number) in seen_numbers:
                raise ValueError(f"{ident}: episode number must be unique and positive in its series")
            seen_numbers.add((series, number))
        else:
            number = None
        raw_date = row.get("date")
        if type(raw_date) is date:
            day = raw_date
        else:
            try:
                day = date.fromisoformat(required(row, "date", ident))
            except ValueError as exc:
                raise ValueError(f"{ident}: use YYYY-MM-DD for release date") from exc
        duration = required(row, "duration", ident)
        if not re.fullmatch(r"(?:[0-9]+:)?[0-9]{1,2}:[0-5][0-9]", duration):
            raise ValueError(f"{ident}: use MM:SS or H:MM:SS for actual runtime")
        if len(duration.split(":")) == 3 and int(duration.split(":")[1]) > 59:
            raise ValueError(f"{ident}: invalid runtime")
        if all(int(part) == 0 for part in duration.split(":")):
            raise ValueError(f"{ident}: runtime must be positive")
        local = str(row.get("audio_file") or "").strip()
        external = str(row.get("audio_url") or "").strip()
        if bool(local) == bool(external):
            raise ValueError(f"{ident}: provide exactly one approved audio file or HTTPS audio URL")
        if local:
            audio = local_asset(root, local, AUDIO, ident)
        else:
            parsed = urlsplit(external)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                    or any(ch.isspace() for ch in external) or parsed.fragment):
                raise ValueError(f"{ident}: audio URL must be public HTTPS")
            audio = external
        refs = row.get("related") or []
        if not isinstance(refs, list) or any(not isinstance(slug, str) or slug not in by_slug for slug in refs):
            raise ValueError(f"{ident}: related records must be existing public article slugs")
        if len(set(refs)) != len(refs):
            raise ValueError(f"{ident}: duplicate related article")
        episode = {"id": ident, "title": title, "summary": summary, "series": series,
            "share_title": share_title, "share_description": share_description,
            **volume_fields(row, title, ident),
            "series_label": SERIES[series], "number": number, "date": day.isoformat(),
            "date_display": day.strftime("%d %B %Y").lstrip("0"), "duration": duration,
            "audio": audio, "external_audio": bool(external), "related": [by_slug[slug] for slug in refs],
            "notes": str(row.get("notes") or "").strip(), "transcript": str(row.get("transcript") or "").strip(),
            **cover_fields(root, row, ident)}
        if not episode["cover"]:
            episode.update({key: show[key] for key in ("cover", "cover_alt")})
        episodes.append(episode)
    episodes.sort(key=lambda item: (item["date"], item["number"] or 0, item["id"]), reverse=True)
    show["groups"] = group_podcast(episodes)
    return show, episodes
