# Video Walkthrough Script — Web Research Agent (Built from Scratch)

> **Estimated Runtime:** ~5–6 Minutes (Full YouTube / LinkedIn Walkthrough) + Bonus 60-Second Short Script at the end.  
> **Key Highlight:** **100% Built from Scratch** — No LangChain, No LangGraph, No CrewAI, No LlamaIndex. Built directly with pure Python `asyncio`, FastAPI, official Google Gemini (`google-genai`) & Tavily Search SDKs, Neon PostgreSQL, and vanilla HTML/CSS/JS.

---

## Pre-Recording Checklist

- Open the Web Research Agent in your browser (desktop wide view, plus optionally resize to mobile view or show a phone later).
- Have a strong research topic ready (for example: *"AI market trends and startup ecosystem in India 2025–2026"* or a comparison topic with real numbers so Chart.js graphs or Mermaid diagrams appear naturally).
- Keep `app/agent.py` and `README.md` open in your editor so you can briefly show the zero-framework Python implementation.

---

## Scene 1: Hook & Introduction (0:00 – 0:35)

**[ON SCREEN: Show the Web Research Agent home screen with the custom logo and composer card]**

> **Speak:**  
> "Hi everyone, I'm Shubham Kumar, and today I want to walk you through my **Web Research Agent** — a full-stack AI deep research assistant that I built completely from scratch.  
>  
> And before we dive in, one important engineering highlight: this project does **not** use LangChain, LangGraph, CrewAI, or LlamaIndex. Every part of the agentic pipeline — query planning, concurrent web search, adaptive gap checking, live thought streaming, and cited report generation — is written directly in pure Python using `asyncio` and the official Google Gemini and Tavily SDKs."

---

## Scene 2: The Problem & Why I Built It (0:35 – 1:25)

**[ON SCREEN: Stay on the landing screen or briefly show the architecture section in README.md]**

> **Speak:**  
> "There were two main problems I wanted to solve when building this:  
>  
> **First, from a user perspective:** standard AI chatbots often rely on stale training data, skip verifiable source links, or hallucinate details. On the other hand, doing deep research manually on Google means opening 15 to 20 browser tabs, reading through articles, cross-checking facts, and formatting everything into a document yourself — which takes hours.  
>  
> **Second, from a developer perspective:** most AI agent projects today are thin wrappers around heavy orchestration frameworks like LangChain or LangGraph. When you rely on those frameworks, you often give up fine-grained control over live reasoning streams, exact token-by-token UI responsiveness, mid-flight cancellation, and how concurrent search waves are scheduled.  
>  
> So I wanted to build a transparent, fast, production-ready research engine completely from scratch, with full control from the Python async loop all the way to the browser UI."

---

## Scene 3: Landing Page, Depth Controls & Search Filters (1:25 – 2:15)

**[ON SCREEN: Click the Shuffle button on Try an Example, toggle the Depth pills, and open the Filters drawer]**

> **Speak:**  
> "Let's walk through the interface. On the New Research screen, we have **105 randomized example topics** — you can click **Shuffle** anytime to get fresh research prompts.  
>  
> Inside the composer box, you can pick from three depth modes:
> - **Quick:** fast overview with up to 3 web searches.
> - **Standard:** balanced report with up to 5 web searches.
> - **Deep:** comprehensive analysis with up to 8 web searches.  
>  
> Next to that is the **Filters** drawer, where you can narrow searches by **Recency** — past 24 hours, week, month, or year — and specify **Include Domains** or **Exclude Domains**, such as focusing on `arxiv.org` and `reuters.com` while filtering out forums.  
>  
> Let's run a live research query now and see what happens under the hood."

**[ON SCREEN: Select a prompt, choose Standard or Deep, and click Research]**

---

## Scene 4: Live Agent Pipeline & Auto-Collapsing Thinking Trace (2:15 – 3:40)

**[ON SCREEN: Show the expandable Thinking accordion moving through Plan → Search → Read → Analyze → Write, showing live queries, domain chips, and streamed model reasoning]**

> **Speak:**  
> "As soon as we start research, the FastAPI backend spins up a background async job and streams live progress to the browser over **Server-Sent Events (SSE)**.  
>  
> Watch the 5-stage Thinking Trace here:
> 1. **Planning:** `create_plan()` breaks the main topic into structured research questions and focused search queries.
> 2. **Concurrent Web Search & Extraction:** Tavily executes those queries concurrently using an `asyncio.Semaphore(3)`, validates public URLs, and extracts full article text.
> 3. **Adaptive Gap Check:** In `Standard` and `Deep` modes, the agent doesn't stop after the first search wave. It runs `identify_gaps()` to check which research questions still lack solid evidence and automatically launches a targeted follow-up wave of searches.
> 4. **Live Reasoning (`thought_delta`):** While this happens, Gemini's reasoning summaries stream directly into the Thinking drawer, alongside the live stop button if you ever want to cancel mid-run.  
>  
> And notice what happens the moment thinking and analysis finish: the Thinking accordion **automatically collapses** into a clean summary pill so your screen stays focused on the live report streaming right below it."

**[ON SCREEN: Briefly show `app/agent.py` in the editor for 3–5 seconds, then return to the finished report]**

---

## Scene 5: Report Experience, Selective Visuals, Citations & Export (3:40 – 4:35)

**[ON SCREEN: Scroll through the report, click an inline citation pill to highlight the source in the sticky right sidebar, show a chart or Mermaid diagram if present, click the user prompt copy icon, Share, and Export menu]**

> **Speak:**  
> "Once the report finishes streaming, here is what you get:
> - Every claim includes clickable inline citation pills linked directly to the **sticky Citations & Sources sidebar** on the right, so you can verify any source in one click.
> - When a workflow or verified quantitative data benefits from a visual, the agent selectively generates **Mermaid diagrams** or interactive **Chart.js graphs** — only where genuinely helpful, never forced onto simple text reports.
> - You can copy your original prompt with one click, copy the raw Markdown, click **Share** to generate a public read-only link (`/report/...`), or open **Export** to download the full formatted report as a **PDF**, **Word document (`.docx`)**, **Markdown**, **HTML**, **Plain Text**, or print view."

---

## Scene 6: Neon PostgreSQL History, Cross-Device Union Sync & Security (4:35 – 5:35)

**[ON SCREEN: Refresh the browser to show both session persistence and the left sidebar shimmer skeleton; open Cross-Device Sync Key and click the `i` info button; click delete `×` to show the confirmation popup; toggle Light/Dark mode and resize briefly to mobile view]**

> **Speak:**  
> "Now let's look at the persistence and multi-device features built for everyday use:
> 1. **Neon PostgreSQL History & Refresh Persistence:** Every browser automatically gets a unique Sync Key, and up to **100** recent sessions are stored in Neon PostgreSQL with real-time search, **Load 10 more** pagination, shimmer loading skeletons, and a delete confirmation popup so nothing gets deleted by mistake. If you refresh the page while reading a report, the app automatically restores that exact research session; if you're on the home screen, it stays on the home screen.
> 2. **Cross-Device Union Sync:** If you research different topics on your phone and your laptop, applying one device's **Cross-Device Sync Key** on the other with **Merge** enabled creates a **union** of both histories — keeping everything from both devices, and preserving repeat searches on the same topic as separate timestamped entries. I also added an **`i` info modal** right beside the Sync Key button explaining how keys, merging, and **New Random Key** rotation work.
> 3. **Rate Limiting & Responsive Layout:** On the backend, a custom **sliding-window IP rate limiter** (`5 requests/hour` by default) protects Gemini and Tavily API quotas. And the entire UI — including the Dark/Light theme switcher, custom SVG logo, and mobile single-line composer and compact filters — adapts smoothly across laptop and mobile screens."

---

## Scene 7: Closing & Repository (5:35 – 6:00)

**[ON SCREEN: Show the GitHub repository (`ShubhamAIML/web-research-agent`) and footer developer links]**

> **Speak:**  
> "The app runs on FastAPI, Neon PostgreSQL, and Render, and all of the source code, `pytest` unit tests, and setup instructions are available on my GitHub repository at **`ShubhamAIML/web-research-agent`**.  
>  
> If you enjoyed this zero-framework deep dive, feel free to check out the repository, give it a star, and let me know what features you'd like to see next. Thanks for watching!"

---

## Bonus: 60-Second Short / LinkedIn Demo Script

> **Speak:**  
> "I built a **Deep Web Research AI Agent completely from scratch** — with zero agent frameworks like LangChain or LangGraph.  
>  
> You enter any topic, choose **Quick, Standard, or Deep** research, and optionally filter by recency or domain. On the backend, a custom Python `asyncio` pipeline plans sub-questions, runs concurrent **Tavily** web searches, performs an adaptive gap-check to fill missing evidence, and streams **Google Gemini's** live reasoning and final cited report to the browser in real time over Server-Sent Events.  
>  
> Once complete, the thinking panel auto-collapses, leaving you with a clean report featuring clickable citations, selective Mermaid diagrams and Chart.js graphs, one-click **PDF and Word (`.docx`)** export, shareable read-only links, and **Neon PostgreSQL cross-device union sync** between your phone and laptop.  
>  
> Check out the full source code and architecture on GitHub!"
