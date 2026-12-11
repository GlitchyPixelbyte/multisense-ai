"""Cloud-safe WebSocket upload, inline image preview, and Blob download helpers.

Why this module exists:
On container/serverless platforms without sticky HTTP session routing (such as
Vercel Container Runtime), Streamlit's built-in HTTP upload endpoint
(`/_stcore/upload_file/{session_id}/{file_id}`) and in-memory media endpoint
(`/media/{file_id}`) can hit a different container instance than the one holding
the active WebSocket `/_stcore/stream` session — producing HTTP 400 (`Invalid
session_id`) or HTTP 404 responses.

These helpers route file uploads directly over the active WebSocket stream via
`st.components.v2.component`, render image previews inline as data URIs, and
generate downloads client-side with `Blob` URLs so every operation succeeds on
both single-process local servers and multi-instance cloud containers.
"""

from __future__ import annotations

import base64
import html
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import streamlit as st

_THEME_PALETTES = {
    "Light": {
        "bg": "#FFFFFF",
        "bgAlt": "#F8FAFC",
        "border": "#CBD5E1",
        "borderFocus": "#2563EB",
        "text": "#0F172A",
        "muted": "#475569",
        "chipBg": "#EFF6FF",
        "chipText": "#1E3A8A",
        "chipBorder": "#BFDBFE",
        "errBg": "#FEF2F2",
        "errText": "#991B1B",
        "errBorder": "#FECACA",
        "btnPrimaryBg": "#2563EB",
        "btnPrimaryText": "#FFFFFF",
        "btnSecBg": "#F8FAFC",
        "btnSecText": "#0F172A",
        "btnSecBorder": "#CBD5E1",
    },
    "Dark": {
        "bg": "#111A2E",
        "bgAlt": "#162036",
        "border": "#26354E",
        "borderFocus": "#60A5FA",
        "text": "#F1F5F9",
        "muted": "#CBD5E1",
        "chipBg": "#1B2A47",
        "chipText": "#DBEAFE",
        "chipBorder": "#3B82F6",
        "errBg": "#3B1820",
        "errText": "#FECACA",
        "errBorder": "#B91C1C",
        "btnPrimaryBg": "#3B82F6",
        "btnPrimaryText": "#FFFFFF",
        "btnSecBg": "#162036",
        "btnSecText": "#F1F5F9",
        "btnSecBorder": "#334155",
    },
}

_UPLOADER_HTML = """
<div class="ms-up-wrap">
  <div class="ms-up-label-row">
    <span class="ms-up-label"></span>
    <span class="ms-up-help" title=""></span>
  </div>
  <div class="ms-up-dropzone" tabindex="0" role="button" aria-label="Upload file">
    <input class="ms-up-input" type="file" style="display:none;" />
    <div class="ms-up-icon">&#128194;</div>
    <div class="ms-up-copy">
      <div class="ms-up-title">Drag &amp; drop file here, or click to browse</div>
      <div class="ms-up-sub"></div>
    </div>
    <button type="button" class="ms-up-browse">Browse files</button>
  </div>
  <div class="ms-up-status" style="display:none;"></div>
  <div class="ms-up-error" style="display:none;"></div>
  <div class="ms-up-chips" style="display:none;"></div>
</div>
"""

_UPLOADER_CSS = """
:host {
  display: block;
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.ms-up-wrap {
  width: 100%;
  box-sizing: border-box;
  color: var(--ms-text, #0F172A);
}
.ms-up-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}
.ms-up-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--ms-text, #0F172A);
}
.ms-up-help {
  font-size: 0.78rem;
  color: var(--ms-muted, #475569);
}
.ms-up-dropzone {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1.5px dashed var(--ms-border, #CBD5E1);
  background: var(--ms-bg, #FFFFFF);
  cursor: pointer;
  transition: border-color 0.16s ease, background-color 0.16s ease, box-shadow 0.16s ease;
  outline: none;
}
.ms-up-dropzone:hover,
.ms-up-dropzone:focus-visible,
.ms-up-dropzone.is-dragover {
  border-color: var(--ms-border-focus, #2563EB);
  background: var(--ms-bg-alt, #F8FAFC);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
}
.ms-up-icon {
  font-size: 1.35rem;
  flex-shrink: 0;
  line-height: 1;
}
.ms-up-copy {
  flex: 1;
  min-width: 0;
}
.ms-up-title {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--ms-text, #0F172A);
}
.ms-up-sub {
  font-size: 0.78rem;
  color: var(--ms-muted, #475569);
  margin-top: 2px;
}
.ms-up-browse {
  flex-shrink: 0;
  padding: 7px 14px;
  border-radius: 8px;
  border: 1px solid var(--ms-btn-sec-border, #CBD5E1);
  background: var(--ms-btn-sec-bg, #F8FAFC);
  color: var(--ms-btn-sec-text, #0F172A);
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}
.ms-up-browse:hover {
  border-color: var(--ms-border-focus, #2563EB);
}
.ms-up-status {
  margin-top: 8px;
  font-size: 0.82rem;
  color: var(--ms-muted, #475569);
}
.ms-up-error {
  margin-top: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 0.82rem;
  background: var(--ms-err-bg, #FEF2F2);
  color: var(--ms-err-text, #991B1B);
  border: 1px solid var(--ms-err-border, #FECACA);
}
.ms-up-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}
.ms-up-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  border-radius: 999px;
  background: var(--ms-chip-bg, #EFF6FF);
  color: var(--ms-chip-text, #1E3A8A);
  border: 1px solid var(--ms-chip-border, #BFDBFE);
  font-size: 0.8rem;
  font-weight: 500;
}
.ms-up-chip-rm,
.ms-up-clear-all {
  background: transparent;
  border: none;
  color: inherit;
  cursor: pointer;
  font-weight: 700;
  font-size: 0.85rem;
  padding: 0 3px;
  line-height: 1;
}
.ms-up-clear-all {
  padding: 5px 10px;
  border-radius: 999px;
  border: 1px solid var(--ms-border, #CBD5E1);
  color: var(--ms-muted, #475569);
  font-size: 0.78rem;
  font-weight: 600;
}
"""

_UPLOADER_JS = """
function formatBytes(n) {
  if (!n || n < 1024) return `${n || 0} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = typeof reader.result === "string" ? reader.result : "";
      const commaIdx = res.indexOf(",");
      resolve(commaIdx >= 0 ? res.slice(commaIdx + 1) : res);
    };
    reader.onerror = () => reject(new Error(`Failed to read '${file.name}'.`));
    reader.readAsDataURL(file);
  });
}

export default function(component) {
  const { setStateValue, parentElement, data } = component;
  const wrap = parentElement.querySelector(".ms-up-wrap");
  if (!wrap) return;

  const theme = (data && data.theme) || {};
  wrap.style.setProperty("--ms-bg", theme.bg || "#FFFFFF");
  wrap.style.setProperty("--ms-bg-alt", theme.bgAlt || "#F8FAFC");
  wrap.style.setProperty("--ms-border", theme.border || "#CBD5E1");
  wrap.style.setProperty("--ms-border-focus", theme.borderFocus || "#2563EB");
  wrap.style.setProperty("--ms-text", theme.text || "#0F172A");
  wrap.style.setProperty("--ms-muted", theme.muted || "#475569");
  wrap.style.setProperty("--ms-chip-bg", theme.chipBg || "#EFF6FF");
  wrap.style.setProperty("--ms-chip-text", theme.chipText || "#1E3A8A");
  wrap.style.setProperty("--ms-chip-border", theme.chipBorder || "#BFDBFE");
  wrap.style.setProperty("--ms-err-bg", theme.errBg || "#FEF2F2");
  wrap.style.setProperty("--ms-err-text", theme.errText || "#991B1B");
  wrap.style.setProperty("--ms-err-border", theme.errBorder || "#FECACA");
  wrap.style.setProperty("--ms-btn-sec-bg", theme.btnSecBg || "#F8FAFC");
  wrap.style.setProperty("--ms-btn-sec-text", theme.btnSecText || "#0F172A");
  wrap.style.setProperty("--ms-btn-sec-border", theme.btnSecBorder || "#CBD5E1");

  const labelEl = wrap.querySelector(".ms-up-label");
  const helpEl = wrap.querySelector(".ms-up-help");
  const zone = wrap.querySelector(".ms-up-dropzone");
  const input = wrap.querySelector(".ms-up-input");
  const browseBtn = wrap.querySelector(".ms-up-browse");
  const subEl = wrap.querySelector(".ms-up-sub");
  const statusEl = wrap.querySelector(".ms-up-status");
  const errEl = wrap.querySelector(".ms-up-error");
  const chipsEl = wrap.querySelector(".ms-up-chips");

  const allowedExts = Array.isArray(data && data.allowed_exts) ? data.allowed_exts : [];
  const multiple = Boolean(data && data.multiple);
  const maxMb = Number((data && data.max_mb) || 20);
  const maxBytes = maxMb * 1024 * 1024;
  const filesMeta = Array.isArray(data && data.files_meta) ? data.files_meta : [];

  labelEl.textContent = (data && data.label) || "Upload file";
  helpEl.textContent = (data && data.help) || "";
  input.multiple = multiple;
  if (allowedExts.length > 0) {
    input.accept = allowedExts.map((ext) => `.${ext}`).join(",");
    subEl.textContent = `Allowed: ${allowedExts.map((e) => e.toUpperCase()).join(", ")} · Max ${maxMb} MB`;
  } else {
    input.accept = "";
    subEl.textContent = `Max ${maxMb} MB`;
  }

  function showError(msg) {
    if (!msg) {
      errEl.style.display = "none";
      errEl.textContent = "";
      return;
    }
    errEl.textContent = msg;
    errEl.style.display = "block";
  }

  function renderChips() {
    chipsEl.innerHTML = "";
    if (!filesMeta.length) {
      chipsEl.style.display = "none";
      return;
    }
    chipsEl.style.display = "flex";
    for (const f of filesMeta) {
      const chip = document.createElement("span");
      chip.className = "ms-up-chip";
      const txt = document.createElement("span");
      txt.textContent = `${f.name} (${formatBytes(f.size)})`;
      const rm = document.createElement("button");
      rm.type = "button";
      rm.className = "ms-up-chip-rm";
      rm.setAttribute("aria-label", `Remove ${f.name}`);
      rm.textContent = "×";
      rm.onclick = (e) => {
        e.stopPropagation();
        setStateValue("action", {
          op: "remove",
          id: f.id,
          nonce: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
        });
      };
      chip.appendChild(txt);
      chip.appendChild(rm);
      chipsEl.appendChild(chip);
    }
    if (filesMeta.length > 1) {
      const clearBtn = document.createElement("button");
      clearBtn.type = "button";
      clearBtn.className = "ms-up-clear-all";
      clearBtn.textContent = "Clear all";
      clearBtn.onclick = (e) => {
        e.stopPropagation();
        setStateValue("action", {
          op: "clear",
          nonce: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
        });
      };
      chipsEl.appendChild(clearBtn);
    }
  }
  renderChips();

  async function handleFiles(fileList) {
    showError("");
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;
    const picked = multiple ? incoming : [incoming[0]];

    const errors = [];
    const prepared = [];
    for (const file of picked) {
      const dotIdx = file.name.lastIndexOf(".");
      const ext = dotIdx >= 0 ? file.name.slice(dotIdx + 1).toLowerCase() : "";
      if (allowedExts.length > 0 && !allowedExts.includes(ext)) {
        errors.push(`Unsupported format for '${file.name}'. Allowed: ${allowedExts.join(", ").toUpperCase()}.`);
        continue;
      }
      if (file.size <= 0) {
        errors.push(`'${file.name}' is empty (0 bytes).`);
        continue;
      }
      if (file.size > maxBytes) {
        errors.push(`'${file.name}' (${formatBytes(file.size)}) exceeds the ${maxMb} MB limit.`);
        continue;
      }
      statusEl.textContent = `Reading ${file.name} (${formatBytes(file.size)})...`;
      statusEl.style.display = "block";
      try {
        const b64 = await readFileAsBase64(file);
        prepared.push({
          id: `${file.name}:${file.size}:${file.lastModified || Date.now()}`,
          name: file.name,
          type: file.type || "",
          size: file.size,
          data_b64: b64,
        });
      } catch (err) {
        errors.push(err && err.message ? err.message : `Could not read '${file.name}'.`);
      }
    }

    statusEl.style.display = "none";
    if (errors.length) {
      showError(errors.join(" "));
    }
    if (prepared.length) {
      setStateValue("action", {
        op: multiple ? "add" : "set",
        items: prepared,
        nonce: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
      });
    }
    input.value = "";
  }

  zone.onclick = () => input.click();
  browseBtn.onclick = (e) => {
    e.stopPropagation();
    input.click();
  };
  zone.onkeydown = (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      input.click();
    }
  };
  zone.ondragover = (e) => {
    e.preventDefault();
    zone.classList.add("is-dragover");
  };
  zone.ondragleave = () => {
    zone.classList.remove("is-dragover");
  };
  zone.ondrop = (e) => {
    e.preventDefault();
    zone.classList.remove("is-dragover");
    if (e.dataTransfer && e.dataTransfer.files) {
      handleFiles(e.dataTransfer.files);
    }
  };
  input.onchange = () => {
    if (input.files && input.files.length) {
      handleFiles(input.files);
    }
  };
}
"""

_DOWNLOAD_HTML = """
<button type="button" class="ms-dl-btn"></button>
"""

_DOWNLOAD_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.ms-dl-btn {
  width: 100%;
  min-height: 38px;
  padding: 8px 14px;
  border-radius: 10px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid var(--ms-dl-border, #CBD5E1);
  background: var(--ms-dl-bg, #F8FAFC);
  color: var(--ms-dl-text, #0F172A);
  transition: filter 0.14s ease, border-color 0.14s ease;
  box-sizing: border-box;
}
.ms-dl-btn:hover {
  border-color: var(--ms-dl-focus, #2563EB);
  filter: brightness(0.98);
}
.ms-dl-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
"""

_DOWNLOAD_JS = """
export default function(component) {
  const { parentElement, data } = component;
  const btn = parentElement.querySelector(".ms-dl-btn");
  if (!btn || !data) return;

  const theme = data.theme || {};
  const isPrimary = data.kind === "primary";
  btn.style.setProperty("--ms-dl-bg", isPrimary ? (theme.btnPrimaryBg || "#2563EB") : (theme.btnSecBg || "#F8FAFC"));
  btn.style.setProperty("--ms-dl-text", isPrimary ? (theme.btnPrimaryText || "#FFFFFF") : (theme.btnSecText || "#0F172A"));
  btn.style.setProperty("--ms-dl-border", isPrimary ? (theme.btnPrimaryBg || "#2563EB") : (theme.btnSecBorder || "#CBD5E1"));
  btn.style.setProperty("--ms-dl-focus", theme.borderFocus || "#2563EB");

  btn.textContent = data.label || "Download";
  btn.disabled = Boolean(data.disabled) || !data.b64;

  btn.onclick = () => {
    if (!data.b64) return;
    const raw = atob(data.b64);
    const bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) {
      bytes[i] = raw.charCodeAt(i);
    }
    const blob = new Blob([bytes], { type: data.mime || "application/octet-stream" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = data.file_name || "download";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
}
"""

def _ensure_component(name: str, *, html: str, css: str, js: str):
    """Return a component callable registered against the currently active Runtime."""
    from streamlit.runtime import Runtime

    def _register():
        return st.components.v2.component(name, html=html, css=css, js=js)

    try:
        if Runtime.exists():
            registry = Runtime.instance().bidi_component_registry
            existing = registry.get(name)
            if existing is not None:
                # Re-use cached callable bound to this runtime without duplicate warnings
                cached = _COMPONENT_CALLABLES.get((id(registry), name))
                if cached is not None:
                    return cached
        fn = _register()
        if Runtime.exists():
            registry = Runtime.instance().bidi_component_registry
            _COMPONENT_CALLABLES[(id(registry), name)] = fn
        return fn
    except Exception:
        return _register()


_COMPONENT_CALLABLES: dict[tuple[int, str], Any] = {}


def _get_uploader_component():
    return _ensure_component(
        "ms_ws_uploader",
        html=_UPLOADER_HTML,
        css=_UPLOADER_CSS,
        js=_UPLOADER_JS,
    )


def _get_downloader_component():
    return _ensure_component(
        "ms_blob_download",
        html=_DOWNLOAD_HTML,
        css=_DOWNLOAD_CSS,
        js=_DOWNLOAD_JS,
    )


@dataclass
class UploadedMemoryFile:
    """Drop-in replacement for Streamlit UploadedFile transmitted over WebSocket."""

    name: str
    data: bytes
    type: str = ""
    id: str = ""

    @property
    def size(self) -> int:
        return len(self.data)

    def getvalue(self) -> bytes:
        return self.data


def _current_palette() -> dict[str, str]:
    mode = st.session_state.get("theme_mode", "Light")
    return _THEME_PALETTES.get(mode, _THEME_PALETTES["Light"])


def apply_ws_uploader_action(
    stored: list[UploadedMemoryFile],
    action: dict[str, Any],
    *,
    multiple: bool,
) -> list[UploadedMemoryFile]:
    """Pure state transition helper for testing and processing component upload actions."""
    op = str(action.get("op") or "").strip().lower()
    if op == "clear":
        return []
    if op == "remove":
        target_id = str(action.get("id") or "")
        return [f for f in stored if f.id != target_id]

    raw_items = action.get("items")
    if not isinstance(raw_items, list):
        return stored

    decoded: list[UploadedMemoryFile] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        b64 = str(item.get("data_b64") or "")
        if not b64:
            continue
        try:
            raw_bytes = base64.b64decode(b64, validate=True)
        except Exception:
            continue
        name = str(item.get("name") or "uploaded_file").strip() or "uploaded_file"
        mime = str(item.get("type") or "")
        fid = str(item.get("id") or f"{name}:{len(raw_bytes)}")
        decoded.append(UploadedMemoryFile(name=name, data=raw_bytes, type=mime, id=fid))

    if not decoded:
        return stored

    if op == "set" or not multiple:
        return [decoded[-1]]

    # Multi-file add: preserve existing order and update matching IDs cleanly
    by_id = {f.id: f for f in stored}
    order = [f.id for f in stored]
    for new_f in decoded:
        if new_f.id not in by_id:
            order.append(new_f.id)
        by_id[new_f.id] = new_f
    return [by_id[fid] for fid in order]


def ws_file_uploader(
    label: str,
    *,
    type: Sequence[str] | None = None,
    accept_multiple_files: bool = False,
    key: str,
    max_size_mb: int = 20,
    help: str | None = None,
) -> list[UploadedMemoryFile] | UploadedMemoryFile | None:
    """WebSocket-backed file uploader immune to multi-instance HTTP 400 errors."""
    files_state_key = f"_ms_ws_files_{key}"
    nonce_state_key = f"_ms_ws_nonce_{key}"
    stored: list[UploadedMemoryFile] = list(st.session_state.get(files_state_key) or [])
    files_meta = [{"id": f.id, "name": f.name, "size": f.size} for f in stored]
    allowed_exts = [str(ext).lstrip(".").lower() for ext in (type or [])]

    result = _get_uploader_component()(
        key=f"ws_up_{key}",
        data={
            "label": label,
            "help": help or "",
            "allowed_exts": allowed_exts,
            "multiple": bool(accept_multiple_files),
            "max_mb": int(max_size_mb),
            "files_meta": files_meta,
            "theme": _current_palette(),
        },
        default={"action": None},
        on_action_change=lambda: None,
    )

    action = getattr(result, "action", None) if result is not None else None
    if isinstance(action, dict):
        nonce = str(action.get("nonce") or "")
        if nonce and nonce != st.session_state.get(nonce_state_key):
            updated = apply_ws_uploader_action(
                stored,
                action,
                multiple=accept_multiple_files,
            )
            st.session_state[files_state_key] = updated
            st.session_state[nonce_state_key] = nonce
            st.rerun()

    if accept_multiple_files:
        return stored
    return stored[0] if stored else None


def _detect_image_mime(raw_bytes: bytes, file_hint: str = "") -> str:
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return "image/webp"
    guessed, _ = mimetypes.guess_type(file_hint)
    if guessed and guessed.startswith("image/"):
        return guessed
    return "image/png"


def render_inline_image(
    source: bytes | str | Path,
    *,
    caption: str | None = None,
    width: int | None = None,
    container: Any = None,
) -> None:
    """Render an image inline as a data URI so previews never depend on `/media/`."""
    target = container if container is not None else st
    hint = ""
    if isinstance(source, (str, Path)):
        p = Path(source)
        if not p.exists():
            target.warning(f"Image preview unavailable: `{p}` not found.")
            return
        raw_bytes = p.read_bytes()
        hint = p.name
    else:
        raw_bytes = bytes(source)

    mime = _detect_image_mime(raw_bytes, hint)
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    width_style = f"width:{int(width)}px;max-width:100%;" if width else "width:100%;max-width:100%;"
    cap_html = (
        f"<figcaption style='margin-top:6px;font-size:0.82rem;color:var(--ms-text-muted, #475569);text-align:center;'>"
        f"{html.escape(caption)}</figcaption>"
        if caption
        else ""
    )
    target.markdown(
        f"<figure style='margin:6px 0 12px 0;padding:8px;border-radius:12px;"
        f"border:1px solid var(--ms-border, #CBD5E1);background:var(--ms-bg-surface, #FFFFFF);'>"
        f"<img src='data:{mime};base64,{b64}' alt='{html.escape(caption or 'Preview image')}' "
        f"style='{width_style}height:auto;display:block;margin:0 auto;border-radius:8px;'/>"
        f"{cap_html}</figure>",
        unsafe_allow_html=True,
    )


def blob_download_button(
    label: str,
    *,
    data: bytes | str,
    file_name: str,
    mime: str,
    key: str,
    type: str = "secondary",
    container: Any = None,
) -> None:
    """Client-side Blob download button immune to ephemeral `/media/` 404 errors."""
    raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
    b64 = base64.b64encode(raw).decode("ascii")
    target = container if container is not None else st
    with target:
        _get_downloader_component()(
            key=f"blob_dl_{key}",
            data={
                "label": label,
                "file_name": file_name,
                "mime": mime,
                "b64": b64,
                "kind": type,
                "theme": _current_palette(),
            },
        )
