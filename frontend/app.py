
import gradio as gr
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Space+Grotesk:wght@400;500;600;700&display=swap');

.gradio-container {
    background: #0b1014 !important;
    color: #d6e2dc !important;
    font-family: 'Space Grotesk', sans-serif !important;
    max-width: 1600px !important;
}

footer { display: none !important; }

h1, h2, h3 {
    font-family: 'Share Tech Mono', monospace !important;
}

#sidebar {
    background: #10191d;
    border: 1px solid #263a35;
    border-radius: 12px;
    padding: 18px;
    min-height: 88vh;
}

#brand {
    color: #62ffad;
    font-family: 'Share Tech Mono', monospace;
    font-size: 25px;
    font-weight: bold;
    letter-spacing: 2px;
}

#subtitle {
    color: #718b7e;
    font-family: 'Share Tech Mono', monospace;
    font-size: 11px;
    letter-spacing: 2px;
}

.nav-btn button {
    background: #17241f !important;
    border: 1px solid #294438 !important;
    color: #b9d6c6 !important;
    text-align: left !important;
    border-radius: 7px !important;
    font-family: 'Share Tech Mono', monospace !important;
}

.nav-btn button:hover {
    background: #1e392b !important;
    border-color: #62ffad !important;
    color: #62ffad !important;
}

.primary-btn button {
    background: #62ffad !important;
    color: #08130d !important;
    border: none !important;
    font-weight: bold !important;
    font-family: 'Share Tech Mono', monospace !important;
}

.secondary-btn button {
    background: #17241f !important;
    color: #62ffad !important;
    border: 1px solid #315c46 !important;
}

.panel {
    background: #111b20;
    border: 1px solid #263a35;
    border-radius: 10px;
    padding: 16px;
}

.metric {
    background: #111b20;
    border: 1px solid #294438;
    border-radius: 10px;
    padding: 16px;
}

.metric-label {
    color: #819b8c;
    font-family: 'Share Tech Mono', monospace;
    font-size: 12px;
}

.metric-value {
    color: #62ffad;
    font-family: 'Share Tech Mono', monospace;
    font-size: 30px;
    font-weight: bold;
}

.page-title {
    color: #62ffad;
    font-family: 'Share Tech Mono', monospace;
    font-size: 27px;
    letter-spacing: 1px;
}

.muted {
    color: #81958b;
}

input, textarea {
    background: #10191d !important;
    border-color: #294438 !important;
    color: #e0eee5 !important;
}

label {
    color: #b9d6c6 !important;
}
"""


def fetch_history():
    response = requests.get(
        f"{API_URL}/history",
        timeout=10
    )
    response.raise_for_status()
    return response.json()


def make_metrics(history):
    total = len(history)
    healthy = sum(1 for item in history if item["status"] == "UP")
    warnings = sum(1 for item in history if item["status"] == "WARNING")
    failures = total - healthy - warnings

    return f"""
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;">
        <div class="metric">
            <div class="metric-label">TOTAL CHECKS</div>
            <div class="metric-value">{total}</div>
        </div>
        <div class="metric">
            <div class="metric-label">HEALTHY</div>
            <div class="metric-value">{healthy}</div>
        </div>
        <div class="metric">
            <div class="metric-label">WARNINGS</div>
            <div class="metric-value" style="color:#ffca69">{warnings}</div>
        </div>
        <div class="metric">
            <div class="metric-label">FAILURES</div>
            <div class="metric-value" style="color:#ff7070">{failures}</div>
        </div>
    </div>
    """


def make_chart(history):
    if not history:
        return go.Figure().update_layout(
            template="plotly_dark",
            title="No monitoring data available",
            paper_bgcolor="#111b20",
            plot_bgcolor="#111b20"
        )

    df = pd.DataFrame(history)
    df["checked_at"] = pd.to_datetime(df["checked_at"])

    fig = px.line(
        df.sort_values("checked_at"),
        x="checked_at",
        y="response_time_ms",
        color="url",
        markers=True,
        title="API RESPONSE TIME HISTORY"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111b20",
        plot_bgcolor="#111b20",
        font=dict(family="Share Tech Mono"),
        xaxis_title="CHECK TIME",
        yaxis_title="RESPONSE TIME (MS)",
        legend_title="API ENDPOINT",
        margin=dict(l=20, r=20, t=55, b=20)
    )

    return fig


def refresh_overview():
    try:
        history = fetch_history()
        metrics = make_metrics(history)
        chart = make_chart(history)

        latest = "No monitoring activity yet."

        if history:
            item = history[-1]
            latest = (
                f"**Latest check:** {item['url']}\n\n"
                f"**Status:** {item['status']} | "
                f"**HTTP:** {item['status_code']}"
            )

        return metrics, chart, latest

    except requests.exceptions.RequestException as e:
        return (
            "<div class='panel'>Backend unavailable. Start FastAPI first.</div>",
            go.Figure(),
            f"Connection error: {str(e)}"
        )


def run_monitor(url):
    if not url or not url.strip():
        return "Enter an API endpoint first.", {}

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        return "Enter a valid HTTP or HTTPS URL.", {}

    try:
        response = requests.get(
            f"{API_URL}/monitor",
            params={"url": url},
            timeout=20
        )
        response.raise_for_status()

        result = response.json()
        status = result["status"]

        if status == "UP":
            message = "🟢 API IS HEALTHY"
        elif status == "WARNING":
            message = "🟡 API RETURNED A WARNING"
        else:
            message = "🔴 API NEEDS ATTENTION"

        return message, result

    except requests.exceptions.RequestException as e:
        return f"Monitoring request failed: {str(e)}", {}


def load_history():
    try:
        history = fetch_history()

        if not history:
            return pd.DataFrame(), "No monitoring history found."

        df = pd.DataFrame(history)

        return df, f"Loaded {len(df)} monitoring records."

    except requests.exceptions.RequestException as e:
        return pd.DataFrame(), f"Could not retrieve history: {str(e)}"


def prepare_diagnostics():
    try:
        history = fetch_history()

        if not history:
            return "No monitoring results available yet. Run an API health check first."

        latest = history[-1]

        response = requests.post(
            f"{API_URL}/diagnose",
            json={
                "result": latest,
                "history": history[-10:]
            },
            timeout=60
        )

        response.raise_for_status()

        return response.json()["diagnosis"]

    except requests.exceptions.RequestException as e:
        return f"AI diagnosis request failed: {str(e)}"

    except Exception as e:
        return f"Unexpected error: {str(e)}"


def backend_status():
    try:
        response = requests.get(
            f"{API_URL}/health",
            timeout=5
        )
        response.raise_for_status()
        return "🟢 Backend connection: ONLINE"

    except requests.exceptions.RequestException:
        return "🔴 Backend connection: OFFLINE"


with gr.Blocks(
    title="API//WATCH - Monitoring Center",
    theme=gr.themes.Base(
        primary_hue="green",
        secondary_hue="slate",
        neutral_hue="slate"
    ),
    css=CSS
) as demo:

    with gr.Row(equal_height=True):

        # SIDEBAR
        with gr.Column(
            scale=1,
            min_width=210,
            elem_id="sidebar"
        ):

            gr.HTML("""
                <div id="brand">API//WATCH</div>
                <div id="subtitle">SYSTEM OPERATIONS CENTER</div>
                <br>
                <div style="color:#62ffad;font-family:monospace;">
                    ● MONITORING INTERFACE
                </div>
            """)

            gr.Markdown("### NAVIGATION")

            overview_btn = gr.Button(
                "▣  Overview",
                elem_classes="nav-btn"
            )

            monitor_btn = gr.Button(
                "⌁  API Monitor",
                elem_classes="nav-btn"
            )

            history_btn = gr.Button(
                "◷  History",
                elem_classes="nav-btn"
            )

            diagnostics_btn = gr.Button(
                "⌘  AI Diagnostics",
                elem_classes="nav-btn"
            )

            settings_btn = gr.Button(
                "⚙  Settings",
                elem_classes="nav-btn"
            )

            gr.Markdown("---")

            connection = gr.Markdown(backend_status())

            refresh_connection = gr.Button(
                "↻ CHECK CONNECTION",
                elem_classes="secondary-btn"
            )

        # MAIN CONTENT
        with gr.Column(scale=5):

            # OVERVIEW PAGE
            with gr.Column(visible=True) as overview_page:

                gr.HTML("""
                    <div class="page-title">SYSTEM OVERVIEW</div>
                    <p class="muted">Real-time API monitoring and performance intelligence.</p>
                """)

                overview_metrics = gr.HTML(
                    "<div class='panel'>Load monitoring data to see metrics.</div>"
                )

                overview_chart = gr.Plot(
                    label="Response Time Analytics"
                )

                latest_activity = gr.Markdown(
                    "No monitoring activity yet."
                )

                refresh_overview_btn = gr.Button(
                    "↻ REFRESH OVERVIEW",
                    elem_classes="primary-btn"
                )

            # MONITOR PAGE
            with gr.Column(visible=False) as monitor_page:

                gr.HTML("""
                    <div class="page-title">API MONITOR</div>
                    <p class="muted">Run health checks against external API endpoints.</p>
                """)

                endpoint_input = gr.Textbox(
                    label="TARGET API ENDPOINT",
                    placeholder="https://api.example.com/health",
                    lines=1
                )

                run_btn = gr.Button(
                    "▶ RUN HEALTH CHECK",
                    elem_classes="primary-btn"
                )

                monitor_status = gr.Markdown()
                monitor_result = gr.JSON(
                    label="MONITORING RESULT"
                )

                run_btn.click(
                    run_monitor,
                    inputs=endpoint_input,
                    outputs=[monitor_status, monitor_result]
                )

            # HISTORY PAGE
            with gr.Column(visible=False) as history_page:

                gr.HTML("""
                    <div class="page-title">MONITORING HISTORY</div>
                    <p class="muted">Review previous API checks and failures.</p>
                """)

                history_btn_load = gr.Button(
                    "↻ LOAD HISTORY",
                    elem_classes="primary-btn"
                )

                history_message = gr.Markdown()
                history_table = gr.Dataframe(
                    interactive=False,
                    wrap=True
                )

                history_btn_load.click(
                    load_history,
                    outputs=[history_table, history_message]
                )

            # DIAGNOSTICS PAGE
            with gr.Column(visible=False) as diagnostics_page:

                gr.HTML("""
                    <div class="page-title">AI DIAGNOSTICS</div>
                    <p class="muted">Prepare monitoring evidence for intelligent troubleshooting.</p>
                """)

                gr.Markdown("""
                ### Diagnostic engine

                Powered by Groq LLM.

                The diagnostic engine analyzes monitoring evidence to:

                - Explain HTTP status codes.
                - Identify possible failure causes.
                - Analyze recent monitoring history.
                - Recommend troubleshooting steps.
                - Suggest preventive measures.

                **Current stage:** AI-powered diagnostics active.
                """)

                diagnostic_btn = gr.Button(
                    "⌘ PREPARE DIAGNOSTIC CONTEXT",
                    elem_classes="primary-btn"
                )

                diagnostic_output = gr.Markdown()

                diagnostic_btn.click(
                    prepare_diagnostics,
                    outputs=diagnostic_output
                )

            # SETTINGS PAGE
            with gr.Column(visible=False) as settings_page:

                gr.HTML("""
                    <div class="page-title">SYSTEM SETTINGS</div>
                    <p class="muted">Application configuration and environment information.</p>
                """)

                gr.Markdown(f"""
                ### Backend configuration

                | Setting | Value |
                |---|---|
                | Backend URL | `{API_URL}` |
                | Backend framework | FastAPI |
                | Frontend framework | Gradio |
                | HTTP method | GET |
                | Monitoring timeout | 10 seconds |
                | History storage | JSON |
                | Logging | Python Logging |

                ### System information

                This dashboard currently uses the existing monitoring engine and history service.
                """)

                settings_connection = gr.Markdown(backend_status())

                settings_refresh = gr.Button(
                    "↻ TEST BACKEND CONNECTION",
                    elem_classes="secondary-btn"
                )

                settings_refresh.click(
                    backend_status,
                    outputs=settings_connection
                )

    # SIDEBAR NAVIGATION
    pages = [
        overview_page,
        monitor_page,
        history_page,
        diagnostics_page,
        settings_page
    ]

    def navigate(page_index):
        return [
            gr.update(visible=(i == page_index))
            for i in range(len(pages))
        ]

    overview_btn.click(
        lambda: navigate(0),
        outputs=pages
    )

    monitor_btn.click(
        lambda: navigate(1),
        outputs=pages
    )

    history_btn.click(
        lambda: navigate(2),
        outputs=pages
    )

    diagnostics_btn.click(
        lambda: navigate(3),
        outputs=pages
    )

    settings_btn.click(
        lambda: navigate(4),
        outputs=pages
    )

    refresh_overview_btn.click(
        refresh_overview,
        outputs=[
            overview_metrics,
            overview_chart,
            latest_activity
        ]
    )

    refresh_connection.click(
        backend_status,
        outputs=connection
    )

    demo.load(
        refresh_overview,
        outputs=[
            overview_metrics,
            overview_chart,
            latest_activity
        ]
    )


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860)),
        share=False
    )
