from __future__ import annotations

import json
from datetime import datetime
from html import escape
from pathlib import Path
from typing import List

from fastapi import FastAPI, File, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from markdown import markdown

from advise import generate_action_plan, generate_application_report, get_company_info
from analyze_market import generate_market_report
from analyze_resume import extract_resume, generate_gap_analysis
from src.extract.extractor import extract_job_posting

APP_TITLE = "JobFlow"
UPLOAD_ROOT = Path("data/uploads")
POSTINGS_DIR = Path("data/postings")
RESUME_DIR = Path("data/resume")
JOBS_DIR = Path("data/jobs")
REPORTS_DIR = Path("reports")

app = FastAPI(title=APP_TITLE)


def _safe_filename(name: str) -> str:
    cleaned = name.strip().replace("..", "").replace("/", "_").replace("\\", "_")
    return cleaned or "upload.pdf"


def _is_pdf(filename: str) -> bool:
    return filename.lower().endswith(".pdf")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return f"""
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{APP_TITLE} - Upload</title>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap');
      :root {{
        color-scheme: light;
        font-family: "Manrope", system-ui, -apple-system, sans-serif;
        background: #f6f7fb;
        color: #111827;
      }}
      body {{
        margin: 0;
        padding: 0;
        min-height: 100vh;
        background:
          radial-gradient(circle at top right, rgba(99, 102, 241, 0.12), transparent 55%),
          radial-gradient(circle at bottom left, rgba(14, 116, 144, 0.12), transparent 55%),
          #f6f7fb;
      }}
      * {{
        box-sizing: border-box;
      }}
      .layout {{
        min-height: 100vh;
        display: flex;
        gap: 0;
        animation: float-in 0.6s ease-out both;
      }}
      .sidebar {{
        width: min(320px, 42vw);
        background: #0f172a;
        color: #e2e8f0;
        padding: 32px 24px;
        display: flex;
        flex-direction: column;
        gap: 24px;
        box-shadow: 16px 0 40px rgba(15, 23, 42, 0.25);
      }}
      .sidebar h1 {{
        margin: 0;
        font-size: 1.6rem;
        letter-spacing: -0.02em;
      }}
      .sidebar p {{
        margin: 0;
        color: #94a3b8;
        line-height: 1.5;
      }}
      .file-list {{
        display: flex;
        flex-direction: column;
        gap: 12px;
      }}
      .file-item {{
        background: rgba(148, 163, 184, 0.12);
        border: 1px solid rgba(148, 163, 184, 0.2);
        padding: 12px 14px;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
      }}
      .file-meta {{
        display: flex;
        flex-direction: column;
        gap: 4px;
      }}
      .file-meta span {{
        font-size: 0.85rem;
        color: #94a3b8;
      }}
      .status {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-size: 0.78rem;
        font-weight: 600;
        color: #e2e8f0;
        background: rgba(15, 118, 110, 0.25);
        padding: 6px 10px;
        border-radius: 999px;
      }}
      .status::before {{
        content: "";
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #34d399;
        box-shadow: 0 0 12px rgba(52, 211, 153, 0.8);
      }}
      .main {{
        flex: 1;
        padding: 48px clamp(24px, 6vw, 64px);
        display: flex;
        flex-direction: column;
        gap: 24px;
      }}
      .headline {{
        display: flex;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
        align-items: flex-end;
      }}
      .headline h2 {{
        margin: 0;
        font-size: clamp(1.9rem, 3vw, 2.6rem);
        letter-spacing: -0.03em;
        color: #0f172a;
      }}
      .headline p {{
        margin: 0;
        color: #64748b;
        max-width: 560px;
      }}
      .upload-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
        gap: 20px;
      }}
      .dropzone {{
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 24px;
        min-height: 190px;
        display: flex;
        flex-direction: column;
        gap: 12px;
        position: relative;
        transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        box-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
      }}
      .dropzone:hover {{
        transform: translateY(-3px);
        border-color: #94a3b8;
        box-shadow: 0 18px 40px rgba(15, 23, 42, 0.12);
      }}
      .dropzone.dragover {{
        border-color: #2563eb;
        box-shadow: 0 18px 40px rgba(37, 99, 235, 0.2);
      }}
      .dropzone h3 {{
        margin: 0;
        font-size: 1.1rem;
        color: #0f172a;
      }}
      .dropzone p {{
        margin: 0;
        color: #64748b;
        line-height: 1.5;
      }}
      .dropzone input[type="file"] {{
        position: absolute;
        inset: 0;
        opacity: 0;
        cursor: pointer;
      }}
      .chip {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 6px 12px;
        border-radius: 999px;
        background: #e0f2fe;
        color: #0369a1;
        font-weight: 600;
        font-size: 0.82rem;
        width: fit-content;
      }}
      .actions {{
        display: flex;
        gap: 12px;
        flex-wrap: wrap;
        align-items: center;
      }}
      .progress-overlay {{
        position: fixed;
        inset: 0;
        background: rgba(15, 23, 42, 0.45);
        display: none;
        align-items: center;
        justify-content: center;
        z-index: 10;
        backdrop-filter: blur(6px);
      }}
      .progress-card {{
        width: min(520px, 92vw);
        background: #ffffff;
        border-radius: 20px;
        padding: 28px;
        box-shadow: 0 24px 60px rgba(15, 23, 42, 0.18);
        border: 1px solid #e2e8f0;
        display: flex;
        flex-direction: column;
        gap: 16px;
      }}
      .progress-card h3 {{
        margin: 0;
        font-size: 1.2rem;
        color: #0f172a;
      }}
      .phase-list {{
        display: grid;
        gap: 12px;
      }}
      .phase-item {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 12px 14px;
        border-radius: 14px;
        border: 1px solid #e2e8f0;
        background: #f8fafc;
      }}
      .phase-item.active {{
        border-color: #2563eb;
        background: #eff6ff;
      }}
      .phase-name {{
        font-weight: 600;
        color: #0f172a;
      }}
      .phase-status {{
        font-size: 0.85rem;
        color: #64748b;
        font-weight: 600;
      }}
      .spinner {{
        width: 18px;
        height: 18px;
        border-radius: 50%;
        border: 2px solid #cbd5f5;
        border-top-color: #2563eb;
        animation: spin 0.8s linear infinite;
        margin-right: 8px;
      }}
      @keyframes spin {{
        to {{ transform: rotate(360deg); }}
      }}
      button {{
        border: none;
        padding: 12px 18px;
        border-radius: 12px;
        font-weight: 700;
        cursor: pointer;
        background: #0f172a;
        color: #f8fafc;
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.18);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
      }}
      button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 18px 30px rgba(15, 23, 42, 0.2);
      }}
      .ghost {{
        background: #ffffff;
        color: #0f172a;
        border: 1px solid #e2e8f0;
        box-shadow: none;
      }}
      .note {{
        color: #64748b;
        font-size: 0.9rem;
      }}
      @media (max-width: 920px) {{
        .layout {{
          flex-direction: column;
        }}
        .sidebar {{
          width: 100%;
          box-shadow: none;
        }}
      }}
      @keyframes float-in {{
        from {{ opacity: 0; transform: translateY(16px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
    </style>
  </head>
  <body>
    <div class="layout">
      <aside class="sidebar">
        <div>
          <h1>JobFlow</h1>
          <p>Organize your resume and target postings. Upload PDFs to trigger analysis.</p>
        </div>
        <div>
          <p style="font-weight:600; color:#e2e8f0; margin-bottom:12px;">Uploaded files</p>
          <div class="file-list" id="file-list">
            <div class="file-item">
              <div class="file-meta">
                <strong>Resume</strong>
                <span>No file selected</span>
              </div>
              <div class="status">Waiting</div>
            </div>
            <div class="file-item">
              <div class="file-meta">
                <strong>Job postings</strong>
                <span>No files selected</span>
              </div>
              <div class="status">Waiting</div>
            </div>
          </div>
        </div>
        <div>
          <p style="font-weight:600; color:#e2e8f0; margin-bottom:8px;">Status</p>
          <p class="note" style="color:#94a3b8;">Uploads are stored locally and analyzed automatically after submit.</p>
        </div>
      </aside>
      <main class="main">
        <div class="headline">
          <div>
            <h2>Upload your resume and job postings</h2>
            <p>Drag and drop PDFs to build targeted insights. We keep everything on this machine.</p>
          </div>
          <div class="chip">PDF only</div>
        </div>
        <form action="/upload" method="post" enctype="multipart/form-data">
          <div class="upload-grid">
            <label class="dropzone" id="resume-zone" for="resume">
              <h3>Resume PDF</h3>
              <p>Drop your latest resume here or click to browse.</p>
              <span class="note" id="resume-label">No file selected</span>
              <input id="resume" name="resume" type="file" accept="application/pdf" required />
            </label>
            <label class="dropzone" id="postings-zone" for="postings">
              <h3>Job Posting PDFs</h3>
              <p>Add one or more target roles. You can upload multiple files.</p>
              <span class="note" id="postings-label">No files selected</span>
              <input id="postings" name="postings" type="file" accept="application/pdf" multiple required />
            </label>
          </div>
          <div class="actions" style="margin-top:24px;">
            <button type="submit">Upload and Analyze</button>
            <button type="button" class="ghost" id="clear-btn">Clear selections</button>
            <span class="note">Tip: use concise file names to keep reports tidy.</span>
          </div>
        </form>
      </main>
    </div>
    <div class="progress-overlay" id="progress-overlay" aria-live="polite">
      <div class="progress-card">
        <h3>Analyzing your upload</h3>
        <p class="note">This can take a minute. We'll run each phase automatically.</p>
        <div class="phase-list">
          <div class="phase-item" data-phase="0">
            <div class="phase-name">Market Analysis</div>
            <div class="phase-status">Queued</div>
          </div>
          <div class="phase-item" data-phase="1">
            <div class="phase-name">Gap Analysis</div>
            <div class="phase-status">Queued</div>
          </div>
          <div class="phase-item" data-phase="2">
            <div class="phase-name">Application Advisor</div>
            <div class="phase-status">Queued</div>
          </div>
        </div>
      </div>
    </div>
    <script>
      const resumeInput = document.getElementById("resume");
      const postingsInput = document.getElementById("postings");
      const resumeLabel = document.getElementById("resume-label");
      const postingsLabel = document.getElementById("postings-label");
      const fileList = document.getElementById("file-list");
      const clearBtn = document.getElementById("clear-btn");
      const progressOverlay = document.getElementById("progress-overlay");
      const phaseItems = Array.from(document.querySelectorAll(".phase-item"));
      const zones = [
        {{ zone: document.getElementById("resume-zone"), input: resumeInput }},
        {{ zone: document.getElementById("postings-zone"), input: postingsInput }},
      ];

      const updateSidebar = () => {{
        const resumeName = resumeInput.files[0]?.name || "No file selected";
        const postingsNames = postingsInput.files.length
          ? `${{postingsInput.files.length}} files selected`
          : "No files selected";
        fileList.innerHTML = `
          <div class="file-item">
            <div class="file-meta">
              <strong>Resume</strong>
              <span>${{resumeName}}</span>
            </div>
            <div class="status">${{resumeInput.files.length ? "Ready" : "Waiting"}}</div>
          </div>
          <div class="file-item">
            <div class="file-meta">
              <strong>Job postings</strong>
              <span>${{postingsNames}}</span>
            </div>
            <div class="status">${{postingsInput.files.length ? "Ready" : "Waiting"}}</div>
          </div>
        `;
        resumeLabel.textContent = resumeName;
        postingsLabel.textContent = postingsNames;
      }};

      zones.forEach(({{ zone, input }}) => {{
        zone.addEventListener("dragover", (event) => {{
          event.preventDefault();
          zone.classList.add("dragover");
        }});
        zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
        zone.addEventListener("drop", (event) => {{
          event.preventDefault();
          zone.classList.remove("dragover");
          if (event.dataTransfer?.files?.length) {{
            input.files = event.dataTransfer.files;
            updateSidebar();
          }}
        }});
        input.addEventListener("change", updateSidebar);
      }});

      clearBtn.addEventListener("click", () => {{
        resumeInput.value = "";
        postingsInput.value = "";
        updateSidebar();
      }});

      const setPhase = (index) => {{
        phaseItems.forEach((item, idx) => {{
          const status = item.querySelector(".phase-status");
          item.classList.toggle("active", idx === index);
          if (idx < index) {{
            status.textContent = "Complete";
          }} else if (idx === index) {{
            status.innerHTML = `<span style="display:flex;align-items:center;"><span class="spinner"></span>Running</span>`;
          }} else {{
            status.textContent = "Queued";
          }}
        }});
      }};

      const startProgress = () => {{
        progressOverlay.style.display = "flex";
        setPhase(0);
        setTimeout(() => setPhase(1), 1400);
        setTimeout(() => setPhase(2), 2800);
      }};

      document.querySelector("form").addEventListener("submit", () => {{
        startProgress();
      }});

      updateSidebar();
    </script>
  </body>
</html>
"""


@app.post("/upload", response_class=HTMLResponse)
def _slugify(value: str) -> str:
    cleaned = []
    for ch in value.lower():
        if ch.isalnum():
            cleaned.append(ch)
        elif ch in ("-", "_"):
            cleaned.append(ch)
        elif ch in (" ", ".", ","):
            cleaned.append("-")
    slug = "".join(cleaned).strip("-")
    return slug or "posting"


def _ensure_dirs() -> None:
    for path in (UPLOAD_ROOT, POSTINGS_DIR, RESUME_DIR, JOBS_DIR, REPORTS_DIR):
        path.mkdir(parents=True, exist_ok=True)


def _write_html_report(title: str, content: str) -> str:
    rendered = markdown(
        content,
        extensions=["fenced_code", "tables", "sane_lists"],
    )
    return f"""
    <section style="margin-top: 32px;">
      <h2>{escape(title)}</h2>
      <div style="background:#fffdfa; padding:16px; border-radius:12px; border:1px solid #efe6d7; line-height:1.6;">
        {rendered}
      </div>
    </section>
    """


def _run_pipeline(resume_path: Path, posting_paths: List[Path]) -> dict:
    _ensure_dirs()

    saved_jobs = []
    for posting_path in posting_paths:
        posting = extract_job_posting(str(posting_path))
        posting.company_research = get_company_info(posting.company_name, verbose=False)
        data = posting.model_dump()
        job_path = JOBS_DIR / posting_path.with_suffix(".json").name
        job_path.write_text(json.dumps(data, indent=2))
        saved_jobs.append(data)

    market_report = generate_market_report(saved_jobs, verbose=False)
    (REPORTS_DIR / "market_analysis.md").write_text(market_report)

    resume_data = extract_resume(str(resume_path), verbose=False)
    (RESUME_DIR / "resume.json").write_text(json.dumps(resume_data, indent=2))

    gap_report = generate_gap_analysis(resume_data, market_report, verbose=False)
    (REPORTS_DIR / "gap_analysis.md").write_text(gap_report)

    posting_reports = []
    for posting_data in saved_jobs:
        company_info = posting_data.get("company_research", "")
        report = generate_application_report(
            posting_data,
            company_info,
            market_report,
            gap_report,
            verbose=False,
        )
        plan = generate_action_plan(gap_report, resume_data, verbose=False)
        title = posting_data.get("job_title", "Application Report")
        slug = _slugify(f"{posting_data.get('company_name','')}-{title}")
        (REPORTS_DIR / f"application_report_{slug}.md").write_text(report)
        (REPORTS_DIR / f"action_plan_{slug}.md").write_text(plan)
        posting_reports.append(
            {
                "title": f"{title} - Application Report",
                "report": report,
                "plan": plan,
            }
        )

    return {
        "market": market_report,
        "gap": gap_report,
        "posting_reports": posting_reports,
    }


async def upload(resume: UploadFile = File(...), postings: List[UploadFile] = File(...)) -> str:
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    upload_dir = UPLOAD_ROOT / timestamp
    upload_dir.mkdir(parents=True, exist_ok=True)

    _ensure_dirs()

    saved = []

    if not _is_pdf(resume.filename or ""):
        return "<p>Resume must be a PDF.</p>"

    resume_name = _safe_filename(resume.filename or "resume.pdf")
    resume_path = upload_dir / f"resume_{resume_name}"
    resume_bytes = await resume.read()
    resume_path.write_bytes(resume_bytes)
    saved.append(resume_path.name)
    resume_target = RESUME_DIR / "resume.pdf"
    resume_target.write_bytes(resume_bytes)

    posting_paths: List[Path] = []
    for posting in postings:
        if not _is_pdf(posting.filename or ""):
            continue
        posting_name = _safe_filename(posting.filename or "posting.pdf")
        posting_path = upload_dir / f"posting_{posting_name}"
        posting_bytes = await posting.read()
        posting_path.write_bytes(posting_bytes)
        posting_target = POSTINGS_DIR / posting_name
        posting_target.write_bytes(posting_bytes)
        posting_paths.append(posting_target)
        saved.append(posting_path.name)

    file_list = "".join(f"<li>{name}</li>" for name in saved)
    try:
        results = await run_in_threadpool(_run_pipeline, resume_target, posting_paths)
    except Exception as exc:
        return f"""
        <html>
          <head>
            <title>{APP_TITLE} - Error</title>
            <style>
              @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap');
              body {{
                font-family: "Manrope", system-ui, -apple-system, sans-serif;
                background: #f6f7fb;
                color: #0f172a;
                padding: 48px;
              }}
              .card {{
                max-width: 720px;
                background: #ffffff;
                padding: 28px;
                border-radius: 18px;
                box-shadow: 0 16px 40px rgba(15, 23, 42, 0.12);
                border: 1px solid #e2e8f0;
              }}
              a {{
                color: #2563eb;
                font-weight: 600;
              }}
            </style>
          </head>
          <body>
            <section class="card">
              <h2>Upload complete, but analysis failed</h2>
              <p>{escape(str(exc))}</p>
              <p><a href=\"/\">Try again</a></p>
            </section>
          </body>
        </html>
        """

    reports_html = _write_html_report("Market Analysis", results["market"])
    reports_html += _write_html_report("Gap Analysis", results["gap"])
    for item in results["posting_reports"]:
        reports_html += _write_html_report(item["title"], item["report"])
        reports_html += _write_html_report("8-Week Action Plan", item["plan"])

    return f"""
    <html>
      <head>
        <title>{APP_TITLE} - Reports</title>
        <style>
          @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap');
          body {{
            font-family: "Manrope", system-ui, -apple-system, sans-serif;
            background: #f6f7fb;
            color: #0f172a;
            padding: 48px;
          }}
          .shell {{
            max-width: 960px;
            margin: 0 auto;
            display: flex;
            flex-direction: column;
            gap: 24px;
          }}
          .card {{
            background: #ffffff;
            padding: 24px;
            border-radius: 18px;
            box-shadow: 0 16px 40px rgba(15, 23, 42, 0.12);
            border: 1px solid #e2e8f0;
          }}
          ul {{
            margin: 0;
            padding-left: 18px;
            color: #475569;
          }}
          a {{
            color: #2563eb;
            font-weight: 600;
          }}
        </style>
      </head>
      <body>
        <div class="shell">
          <section class="card">
            <h2>Upload complete</h2>
            <p>Saved to <code>{upload_dir}</code>.</p>
            <ul>{file_list}</ul>
            <p><a href=\"/\">Upload more</a></p>
          </section>
          <section>
            {reports_html}
          </section>
        </div>
      </body>
    </html>
    """
