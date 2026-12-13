"""
FILE INTEGRITY VERIFICATION SYSTEM
A Streamlit application for SHA-256 baseline creation, verification,
change documentation, and CSV reporting.
"""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from modules.database import (
    append_scan,
    baseline_files,
    load_baseline,
    load_history,
    save_baseline,
    update_history_entry,
)
from modules.hashing import hash_file_map, sha256_bytes
from modules.reports import baseline_report, history_report, scan_report
from modules.verification import (
    STATUS_MISSING,
    STATUS_MODIFIED,
    STATUS_NEW,
    STATUS_UNMODIFIED,
    summarize,
    verify_files,
)

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "sample_files"

st.set_page_config(
    page_title="File Integrity Verification System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    :root {
        --navy: #0b1220;
        --panel: #111c33;
        --panel-2: #16233f;
        --border: #24365c;
        --text: #e6edf7;
        --muted: #9fb0cc;
        --blue: #3b82f6;
        --green: #22c55e;
        --amber: #f59e0b;
        --red: #ef4444;
        --violet: #8b5cf6;
    }
    .stApp {
        background: linear-gradient(180deg, #08101f 0%, #0b1220 45%, #0a1528 100%);
        color: var(--text);
    }
    section[data-testid="stSidebar"] {
        background: #0a1425;
        border-right: 1px solid var(--border);
    }
    section[data-testid="stSidebar"] * { color: var(--text); }
    h1, h2, h3, h4 { color: #f3f7ff !important; letter-spacing: -0.02em; }
    p, label, span, div { color: var(--text); }
    .block-container { padding-top: 1.6rem; padding-bottom: 2rem; }
    .hero {
        background: linear-gradient(120deg, #12264a 0%, #0f1b33 60%, #132a4f 100%);
        border: 1px solid var(--border);
        border-radius: 18px;
        padding: 26px 30px;
        margin-bottom: 22px;
        box-shadow: 0 14px 40px rgba(0,0,0,0.28);
    }
    .hero h1 { margin: 0 0 8px 0; font-size: 2rem; }
    .hero p { margin: 0; color: var(--muted); font-size: 1rem; }
    .card {
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.22);
    }
    .metric-label { color: var(--muted); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.08em; }
    .metric-value { font-size: 2rem; font-weight: 700; margin-top: 4px; }
    .metric-note { color: var(--muted); font-size: 0.78rem; margin-top: 4px; }
    .badge {
        display: inline-block; padding: 3px 10px; border-radius: 999px;
        font-size: 0.74rem; font-weight: 700; letter-spacing: 0.03em;
    }
    .badge-unmodified { background: rgba(34,197,94,0.16); color: #4ade80; border: 1px solid rgba(34,197,94,0.35); }
    .badge-modified { background: rgba(239,68,68,0.16); color: #f87171; border: 1px solid rgba(239,68,68,0.35); }
    .badge-new { background: rgba(59,130,246,0.18); color: #60a5fa; border: 1px solid rgba(59,130,246,0.35); }
    .badge-missing { background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.35); }
    .hash { font-family: "Courier New", monospace; font-size: 0.78rem; word-break: break-all; color: #b9cdf0; }
    table.verify { width: 100%; border-collapse: collapse; margin-top: 10px; }
    table.verify th { text-align: left; color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; padding: 10px 12px; border-bottom: 1px solid var(--border); }
    table.verify td { padding: 12px; border-bottom: 1px solid rgba(36,54,92,0.65); vertical-align: top; font-size: 0.9rem; }
    .stButton > button {
        background: linear-gradient(135deg, #2563eb, #1d4ed8);
        color: white; border: 0; border-radius: 10px; padding: 0.55rem 1.1rem; font-weight: 600;
    }
    .stButton > button:hover { background: linear-gradient(135deg, #3b82f6, #2563eb); color: white; }
    .stDownloadButton > button {
        background: #16233f; color: #dbeafe; border: 1px solid #33507f; border-radius: 10px;
    }
    .stTextInput input, .stTextArea textarea { background: #0d1930; color: var(--text); border: 1px solid var(--border); }
    div[data-testid="stDataFrame"] { border: 1px solid var(--border); border-radius: 12px; }
    .small-muted { color: var(--muted); font-size: 0.86rem; }
    .section-title { margin-top: 8px; margin-bottom: 4px; }
    .divider { height: 1px; background: var(--border); margin: 18px 0; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

STATUS_CLASS = {
    STATUS_UNMODIFIED: "badge-unmodified",
    STATUS_MODIFIED: "badge-modified",
    STATUS_NEW: "badge-new",
    STATUS_MISSING: "badge-missing",
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def human_size(size: int | float) -> str:
    value = float(size)
    for unit in ["B", "KB", "MB", "GB"]:
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def badge(status: str) -> str:
    css = STATUS_CLASS.get(status, "badge-new")
    return f'<span class="badge {css}">{html.escape(status)}</span>'


def metric_card(label: str, value: int | str, note: str = "", color: str = "#60a5fa") -> str:
    return f"""
    <div class="card">
        <div class="metric-label">{html.escape(label)}</div>
        <div class="metric-value" style="color:{color}">{html.escape(str(value))}</div>
        <div class="metric-note">{html.escape(note)}</div>
    </div>
    """


def file_source_panel(key: str) -> dict[str, bytes]:
    """Upload controls shared by scanner, hash, and verification pages."""
    st.session_state.setdefault("files", {})
    st.session_state.setdefault("file_meta", {})
    uploaded = st.file_uploader(
        "Upload one or more files",
        accept_multiple_files=True,
        key=f"{key}_uploader",
        help="Files are hashed in memory. Nothing is uploaded to a remote server.",
    )
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("Use uploaded files", key=f"{key}_use", use_container_width=True):
            if not uploaded:
                st.warning("Choose at least one file first.")
            else:
                st.session_state["files"] = {
                    item.name: item.getvalue() for item in uploaded
                }
                st.session_state["file_meta"] = {}
                st.success(f"Loaded {len(uploaded)} file(s).")
    with col2:
        if st.button("Load sample files", key=f"{key}_sample", use_container_width=True):
            samples = {}
            meta = {}
            if SAMPLE_DIR.exists():
                for path in sorted(SAMPLE_DIR.glob("*")):
                    if path.is_file():
                        stat = path.stat()
                        samples[path.name] = path.read_bytes()
                        meta[path.name] = {
                            "size": stat.st_size,
                            "modified": datetime.fromtimestamp(stat.st_mtime)
                            .astimezone()
                            .isoformat(timespec="seconds"),
                        }
            if samples:
                st.session_state["files"] = samples
                st.session_state["file_meta"] = meta
                st.success(f"Loaded {len(samples)} sample file(s).")
            else:
                st.error("Sample files were not found.")
    with col3:
        if st.button("Clear file list", key=f"{key}_clear", use_container_width=True):
            st.session_state["files"] = {}
            st.session_state["file_meta"] = {}
            st.info("File list cleared.")

    files = st.session_state.get("files", {})
    if files:
        st.caption(f"Active file set: {len(files)} file(s)")
    return files


def render_verification_table(entries: list[dict]) -> None:
    rows = []
    for entry in entries:
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(entry.get('filename', '')))}</td>"
            f"<td>{badge(str(entry.get('status', '')))}</td>"
            f"<td class='hash'>{html.escape(str(entry.get('old_hash', '')) or '—')}</td>"
            f"<td class='hash'>{html.escape(str(entry.get('new_hash', '')) or '—')}</td>"
            f"<td>{html.escape(str(entry.get('classification', '')))}</td>"
            "</tr>"
        )
    table = (
        "<table class='verify'><thead><tr>"
        "<th>File</th><th>Status</th><th>Previous hash</th><th>Current hash</th><th>Classification</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )
    st.markdown(table, unsafe_allow_html=True)


def page_dashboard() -> None:
    st.markdown(
        """
        <div class="hero">
            <h1>🛡️ File Integrity Verification System</h1>
            <p>Record SHA-256 baselines, detect tampering, and document every change with confidence.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    baseline = baseline_files()
    last_scan = st.session_state.get("last_scan")
    if last_scan:
        summary = summarize(last_scan["entries"])
    else:
        summary = {
            "total": 0,
            STATUS_UNMODIFIED: 0,
            STATUS_MODIFIED: 0,
            STATUS_NEW: 0,
            STATUS_MISSING: 0,
        }

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(metric_card("Total scanned", summary["total"], "Latest verification run", "#60a5fa"), unsafe_allow_html=True)
    with c2:
        st.markdown(metric_card("Verified", summary[STATUS_UNMODIFIED], "Hash matches baseline", "#4ade80"), unsafe_allow_html=True)
    with c3:
        st.markdown(metric_card("Modified", summary[STATUS_MODIFIED], "Hash mismatch detected", "#f87171"), unsafe_allow_html=True)
    with c4:
        st.markdown(metric_card("Missing", summary[STATUS_MISSING], "Baseline file absent", "#fbbf24"), unsafe_allow_html=True)
    with c5:
        st.markdown(metric_card("New files", summary[STATUS_NEW], "Not in baseline", "#a78bfa"), unsafe_allow_html=True)

    st.markdown("### System snapshot")
    left, right = st.columns([1.4, 1])
    with left:
        if last_scan:
            st.markdown(
                f"<div class='card'><b>Last verification:</b> {html.escape(last_scan['timestamp'])}<br>"
                f"<span class='small-muted'>Scan ID: {html.escape(last_scan['scan_id'])}</span></div>",
                unsafe_allow_html=True,
            )
        else:
            st.info("No verification has been run in this session. Open **Integrity Verification** to scan your files.")
    with right:
        st.markdown(
            f"<div class='card'><div class='metric-label'>Baseline records</div>"
            f"<div class='metric-value' style='color:#93c5fd'>{len(baseline)}</div>"
            f"<div class='metric-note'>Saved SHA-256 fingerprints</div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("### Quick actions")
    st.markdown(
        "<div class='card'>Use the sidebar to upload files, generate hashes, save a baseline, "
        "run verification, classify changes, and export CSV reports.</div>",
        unsafe_allow_html=True,
    )


def page_scanner() -> None:
    st.title("📁 File Scanner")
    st.caption("Upload files or load the bundled samples to inspect names, sizes, dates, and hashes.")
    files = file_source_panel("scanner")
    if not files:
        st.info("No files loaded yet.")
        return

    records = hash_file_map(files, st.session_state.get("file_meta"))
    df = pd.DataFrame(records)
    df["size"] = df["size"].map(human_size)
    st.dataframe(
        df.rename(columns={"filename": "File name", "size": "Size", "modified": "Modified / loaded", "hash": "SHA-256"}),
        use_container_width=True,
        hide_index=True,
    )
    st.caption("Bundled samples use their real on-disk modification time. Browser uploads do not expose an original modification date, so their load time is shown.")


def page_hash_generator() -> None:
    st.title("🔐 Hash Generator")
    st.caption("Generate a full SHA-256 fingerprint for every selected file and save it as the baseline.")
    files = file_source_panel("hashgen")
    if not files:
        st.info("Load files to generate hashes.")
        return

    records = hash_file_map(files, st.session_state.get("file_meta"))
    st.dataframe(
        pd.DataFrame(records).rename(columns={"filename": "File name", "size": "Size", "modified": "Timestamp", "hash": "SHA-256"}),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Save baseline")
    st.warning("Saving replaces the current baseline. Verification itself never overwrites the baseline.")
    confirm = st.checkbox("I understand and want to replace the saved baseline with these hashes.", key="confirm_baseline")
    if st.button("💾 Save as new baseline", disabled=not confirm):
        baseline = {}
        stamp = now_iso()
        for record in records:
            baseline[str(record["filename"])] = {
                "hash": record["hash"],
                "size": record["size"],
                "modified": record["modified"],
                "baseline_at": stamp,
            }
        save_baseline(baseline)
        st.success(f"Baseline saved for {len(baseline)} file(s).")
        st.rerun()


def page_verification() -> None:
    st.title("✅ Integrity Verification")
    st.caption("Compare current files against the saved baseline. The baseline is never changed by this scan.")
    files = file_source_panel("verify")
    if not files:
        st.info("Load the files you want to verify.")
        return

    if st.button("🔍 Run verification", type="primary"):
        baseline = baseline_files()
        entries = verify_files(files, baseline)
        scan_id = append_scan(entries)
        st.session_state["last_scan"] = {
            "scan_id": scan_id,
            "timestamp": now_iso(),
            "entries": entries,
        }
        st.success(f"Verification complete. Scan ID: {scan_id}")

    last_scan = st.session_state.get("last_scan")
    if not last_scan:
        st.info("Run a verification to see results.")
        return

    summary = summarize(last_scan["entries"])
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total", summary["total"])
    c2.metric("Unmodified", summary[STATUS_UNMODIFIED])
    c3.metric("Modified", summary[STATUS_MODIFIED])
    c4.metric("New", summary[STATUS_NEW])
    c5.metric("Missing", summary[STATUS_MISSING])

    st.markdown("### Scan results")
    render_verification_table(last_scan["entries"])
    st.caption("Classify each change and add remarks in **Change History**. The scan has already been recorded.")


def page_history() -> None:
    st.title("🕘 Change History")
    st.caption("Every verification scan is preserved. Classify changes as Expected or Unexpected and add remarks.")
    history = load_history()
    if not history:
        st.info("No scan history yet. Run a verification first.")
        return

    rows = []
    for scan in history:
        for entry in scan.get("entries", []):
            rows.append(
                {
                    "scan_id": scan.get("scan_id", ""),
                    "timestamp": scan.get("timestamp", ""),
                    "filename": entry.get("filename", ""),
                    "status": entry.get("status", ""),
                    "old_hash": entry.get("old_hash", ""),
                    "new_hash": entry.get("new_hash", ""),
                    "classification": entry.get("classification", "Unexpected"),
                    "remarks": entry.get("remarks", ""),
                }
            )
    df = pd.DataFrame(rows)
    edited = st.data_editor(
        df,
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        column_config={
            "scan_id": st.column_config.TextColumn("Scan ID", disabled=True),
            "timestamp": st.column_config.TextColumn("Timestamp", disabled=True),
            "filename": st.column_config.TextColumn("File", disabled=True),
            "status": st.column_config.TextColumn("Status", disabled=True),
            "old_hash": st.column_config.TextColumn("Old hash", disabled=True),
            "new_hash": st.column_config.TextColumn("New hash", disabled=True),
            "classification": st.column_config.SelectboxColumn("Classification", options=["Expected", "Unexpected", "Under review"]),
            "remarks": st.column_config.TextColumn("Remarks"),
        },
        key="history_editor",
    )
    if st.button("💾 Save classifications and remarks"):
        for _, row in edited.iterrows():
            update_history_entry(
                str(row["scan_id"]),
                str(row["filename"]),
                str(row["classification"]),
                str(row["remarks"]),
            )
        st.success("History updated.")
        st.rerun()

    st.markdown("### Scan timeline")
    for scan in reversed(history[-10:]):
        summary = summarize(scan.get("entries", []))
        st.markdown(
            f"<div class='card'><b>{html.escape(scan.get('scan_id',''))}</b> "
            f"<span class='small-muted'>· {html.escape(scan.get('timestamp',''))}</span><br>"
            f"<span class='small-muted'>Total {summary['total']} · Unmodified {summary[STATUS_UNMODIFIED]} · "
            f"Modified {summary[STATUS_MODIFIED]} · New {summary[STATUS_NEW]} · Missing {summary[STATUS_MISSING]}</span></div>",
            unsafe_allow_html=True,
        )
        st.write("")


def page_reports() -> None:
    st.title("📊 Reports")
    st.caption("Download clean CSV reports for your baseline, latest scan, and complete history.")
    baseline = baseline_files()
    history = load_history()
    last_scan = st.session_state.get("last_scan")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Baseline report")
        st.write(f"{len(baseline)} baseline record(s)")
        st.download_button(
            "⬇️ Download baseline CSV",
            data=baseline_report(baseline),
            file_name="baseline_report.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with col2:
        st.markdown("### Latest scan report")
        if last_scan:
            st.write(f"Scan {last_scan['scan_id']}")
            st.download_button(
                "⬇️ Download scan CSV",
                data=scan_report(last_scan["entries"], last_scan["scan_id"]),
                file_name="latest_scan_report.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("Run a verification to generate a scan report.")

    st.markdown("### Complete history report")
    st.write(f"{len(history)} scan(s) recorded")
    st.download_button(
        "⬇️ Download full history CSV",
        data=history_report(history),
        file_name="integrity_history.csv",
        mime="text/csv",
        use_container_width=True,
    )


def page_about() -> None:
    st.title("ℹ️ About Project")
    st.markdown(
        """
        ### File integrity
        File integrity means that a file remains exactly as it was when it was trusted:
        the same bytes, with no accidental corruption or deliberate tampering.

        ### Cryptographic hashing
        A cryptographic hash function takes any input and produces a fixed-length
        fingerprint. Even a one-character change produces a completely different
        output, which makes hashes ideal for detecting modifications.

        ### SHA-256
        SHA-256 (Secure Hash Algorithm, 256-bit) is part of the SHA-2 family. It
        produces a 64-character hexadecimal digest. It is deterministic, fast,
        and designed so that finding two different inputs with the same hash is
        computationally infeasible.

        ### Why verification matters
        - Detects unauthorized or accidental changes to lab files.
        - Preserves evidence of what changed and when.
        - Supports audits, backups, and incident response.
        - Separates expected updates from suspicious modifications.

        ### Real-world applications
        - Software supply-chain verification and release signing.
        - Digital forensics and evidence integrity.
        - Backup validation and disaster recovery.
        - Compliance and configuration monitoring.
        - Detecting tampering in documents and datasets.

        ### How this project works
        1. Load files and generate real SHA-256 hashes.
        2. Save the hashes as a baseline after explicit confirmation.
        3. Upload the same files later and run verification.
        4. The app classifies each file as UNMODIFIED, MODIFIED, NEW FILE, or MISSING FILE.
        5. Every scan is written to history, where changes can be classified and annotated.
        6. Export CSV reports for documentation.

        ### Privacy
        Hashing happens locally in the Streamlit process. Files are not sent to an external service.
        """
    )
    st.markdown("---")
    st.caption("College project · Python 3 · Streamlit · SHA-256 · Pandas · JSON/CSV")


def main() -> None:
    st.sidebar.markdown("## 🛡️ Integrity Suite")
    st.sidebar.caption("SHA-256 verification console")
    page = st.sidebar.radio(
        "Navigation",
        [
            "Dashboard",
            "File Scanner",
            "Hash Generator",
            "Integrity Verification",
            "Change History",
            "Reports",
            "About Project",
        ],
        label_visibility="collapsed",
    )
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "<span class='small-muted'>Baseline records are only replaced after explicit confirmation. "
        "Verification never modifies them.</span>",
        unsafe_allow_html=True,
    )

    if page == "Dashboard":
        page_dashboard()
    elif page == "File Scanner":
        page_scanner()
    elif page == "Hash Generator":
        page_hash_generator()
    elif page == "Integrity Verification":
        page_verification()
    elif page == "Change History":
        page_history()
    elif page == "Reports":
        page_reports()
    else:
        page_about()


if __name__ == "__main__":
    main()
