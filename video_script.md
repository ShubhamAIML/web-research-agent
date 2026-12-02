# Video Walkthrough Script — Web Research Agent (Built from Scratch)

> **Total Runtime:** ~5–6 Minutes (Full YouTube / LinkedIn Demo) + Bonus 60-Second Reel Script at the end.  
> **Key Highlight:** **100% Built from Scratch** — No LangChain, No LangGraph, No CrewAI, No LlamaIndex. Pure Python `asyncio` + FastAPI + Google Gemini (`google-genai`) + Tavily Search + Neon PostgreSQL + Vanilla HTML/CSS/JS.

---

## Pre-Recording Checklist

- Open app on browser (Desktop wide view + ready to show Mobile inspect view or phone).
- Have a good research prompt ready (e.g., *"AI market trends and startup ecosystem in India 2025–2026"* or a comparison topic with numbers so Charts/Mermaid can show up naturally).
- Keep `app/agent.py` and `README.md` open in your editor to flash the zero-framework code briefly during the architecture section.
- Turn on Dark Mode or Light Mode cleanly (show the theme toggle live during demo!).

---

## Scene 1: Hook & Intro (0:00 – 0:35)

**[ON SCREEN: Show the Web Research Agent home screen with logo & composer box]**

> **Speak:**  
> "Hey everyone, main hoon Shubham Kumar, aur aaj main aapko dikhane wala hoon mera **Web Research Agent** — ek full-stack AI deep research assistant jo maine **bilkul zero se, scratch se** build kiya hai.  
>  
> Sabse important baat: isme maine **LangChain, LangGraph, CrewAI, ya LlamaIndex** jaisa koi bhi agent framework use **nahi** kiya hai. Poori agentic pipeline — planning, concurrent web search, gap checking, real-time thinking trace streaming, aur citation-backed report generation — sab **pure Python `asyncio`** aur official **Gemini (`google-genai`)** & **Tavily** SDKs par custom-built hai."

---

## Scene 2: Problem Statement — Why I Built This (0:35 – 1:25)

**[ON SCREEN: Quick split or show normal LLM limitations / open tabs problem, then switch back to the app]**

> **Speak:**  
> "Isko banane ke piche **2 main problems** thin:  
>  
> **Pehli problem (User side):** Jab hum kisi bhi normal AI chatbot se deep topic poochte hain, to ya to outdated data milta hai, ya hallucinations hote hain, aur verified source links nahi milte. Aur agar hum khud Google par research karein, to 15–20 tabs kholo, articles padho, data compare karo, phir Word/PDF me report banao — isme ghanto lag jaate hain.  
>  
> **Doosri problem (Developer side):** Zyadatar AI agent projects heavy frameworks like LangChain ya LangGraph ke wrapper hote hain, jahan aapko fine-grained control nahi milta — jaise live reasoning stream karna (`thought_delta`), exact token streaming, mid-run cancellation, ya concurrent async search waves control karna.  
>  
> Isliye maine socha kyun na **khud ka lightweight, transparent, production-ready research engine** scratch se banaya jaye."

---

## Scene 3: Home Screen, Depth Modes & Filters Walkthrough (1:25 – 2:15)

**[ON SCREEN: Hover over New Research UI, click Shuffle button, toggle Depth pills, click Filters button]**

> **Speak:**  
> "Chaliye UI dekhte hain. Ye hamara clean landing page hai — **105 randomized example topics** ke saath, jahan aap **Shuffle** karke naye ideas try kar sakte ho.  
>  
> Composer box me aap koi bhi research topic daal sakte ho, aur neeche aapko **3 Research Depth modes** milte hain:
> - **Quick:** Fast overview ke liye (up to 3 web searches)
> - **Standard:** Balanced depth (up to 5 web searches)
> - **Deep:** Exhaustive deep dive (up to 8 web searches)  
>  
> Bagal me **Filters** drawer hai jahan aap **Recency** (Past 24 hours, week, month, year) aur **Include / Exclude Domains** (jaise sirf `arxiv.org` ya `reuters.com`, aur `quora.com` exclude karna) set kar sakte ho.  
>  
> Ab chaliye ek live research run karke dekhte hain."

**[ON SCREEN: Type or click an example topic, select Standard or Deep, click Research]**

---

## Scene 4: Under the Hood — Pure Python Agent Loop & Live SSE Streaming (2:15 – 3:40)

**[ON SCREEN: Show the 5-stage Thinking Accordion expanding live (`Plan → Search → Read → Analyze → Write`), live queries, source chips, and streamed reasoning]**

> **Speak:**  
> "Jaise hi hum **Research** click karte hain, backend par `FastAPI` ek background async task start karta hai aur browser **Server-Sent Events (SSE)** se live events receive karta hai.  
>  
> Yahan dekho ye **5-stage Thinking Trace**:
> 1. **Plan:** Sabse pehle `create_plan()` Gemini ko bolta hai topic ko sub-questions aur focused search queries me todne ke liye.
> 2. **Search & Read:** Phir **Tavily** saari search queries ko **`asyncio.Semaphore(3)`** ke through **concurrently** execute karta hai, public URLs validate karta hai, aur full page content extract karta hai.
> 3. **Adaptive Gap Check:** `Standard` aur `Deep` modes me agent rukta nahi hai — woh check karta hai (`identify_gaps`) ki kaun-kaun se research questions ka abhi solid evidence nahi mila, aur automatically ek **follow-up search wave** chalata hai un gaps ko fill karne ke liye!
> 4. **Analyze & Stream:** Is poore process me Gemini ka live reasoning (`thought_delta`) yahan stream hota rehta hai.  
>  
> Aur jaise hi thinking complete hoti hai aur final report likhna start hota hai — dekho, ye thinking dropdown **automatically collapse** ho jata hai taaki aapka poora focus live streamed report par rahe!"

**[ON SCREEN: Flash `app/agent.py` briefly for 3–5 seconds if recording IDE, then switch back to the streaming report]**

---

## Scene 5: Interactive Report, Visuals, Citations & Multi-Format Export (3:40 – 4:35)

**[ON SCREEN: Scroll the completed report; click an inline citation pill `[1]` to highlight the source on the right sticky sidebar; show a Mermaid diagram or Chart.js graph if present; click Prompt Copy, Share, and Export menu]**

> **Speak:**  
> "Report stream hone ke baad dekhiye:
> - Har claim ke paas clickable **citation pills** hain — kisi par bhi click karo to right-side ki **sticky Citations & Sources sidebar** me exact source highlight ho jata hai.
> - Jahan zaroori ho — jaise workflow/architecture ya verified numeric trends — wahan agent selectively **Mermaid diagrams** aur **Chart.js interactive graphs** bhi render karta hai (har jagah force nahi karta, sirf jahan data genuinely clear ho).
> - Upar aap apne **User Prompt** ko ek click me copy kar sakte ho, poori **Markdown** copy kar sakte ho, **Share** button se ek public read-only link (`/report/...`) copy kar sakte ho, ya **Export** menu se ek click me **PDF, Word (`.docx`), Markdown, HTML, ya Plain Text** download kar sakte ho!"

---

## Scene 6: Neon PostgreSQL Sync, Cross-Device Union Merge & Production Hardening (4:35 – 5:35)

**[ON SCREEN: Refresh browser (`Ctrl+R`) to show active research restores & left sidebar shimmer loading; open `Cross-Device Sync Key` modal and click the `i` info button; click `×` on a history item to show the confirmation popup; toggle Dark/Light mode; scroll to footer & resize to Mobile view]**

> **Speak:**  
> "Ab kuch production-level features jo is app ko real-world usable banate hain:
> 1. **Neon PostgreSQL History + Refresh Persistence:** Har browser ko ek unique Sync Key milti hai, aur latest **100 sessions** Neon DB me save hote hain — pagination (**Load 10 more**), live search, delete confirmation modal, aur shimmer loading skeleton ke saath. Agar aap page **refresh** karoge to aap wapas usi open research report par land karoge (aur home page par the to home page par!).
> 2. **Cross-Device Union Merge:** Laptop aur phone dono ka research combine karna ho, to ek device ki **Cross-Device Sync Key** doosre par apply karo. **Merge** option se dono devices ki saari research **union** ho jaati hai — aur agar same topic par 2 alag runs hue hain, to dono timestamps ke saath alag-alag preserve rehte hain. Saath hi bagal me **`i` info modal** hai jo key rotation (`New Random Key`) aur merge logic samjhata hai.
> 3. **Rate Limiting & Responsive UI:** Backend par custom **sliding-window IP rate limiter** (`5 runs/hour`) API quota protect karta hai. Aur poora UI — mobile single-line composer, compact filters, Dark/Light theme, custom SVG logo — completely responsive hai."

---

## Scene 7: Outro & CTA (5:35 – 6:00)

**[ON SCREEN: Show GitHub repo & Render deployment / Footer developer links]**

> **Speak:**  
> "Ye poora project **FastAPI + Neon PostgreSQL + Render** par deployed hai, aur poora clean source code + tests (`pytest`) + documentation mere GitHub repo **`ShubhamAIML/web-research-agent`** par available hai.  
>  
> Agar aapko ye scratch-built agent architecture pasand aaya ho, to video ko like karein, repo ko star karein, aur comments me batayein next feature kya add karna chahiye. Milte hain next video me!"

---

## Bonus: Short 60-Second LinkedIn / Instagram Reel Script

> **Speak (Fast & Energetic):**  
> "Maine ek **Deep Web Research AI Agent** banaya hai — **bina LangChain aur bina LangGraph ke, 100% scratch se.**  
>  
> Isme kya hota hai? Aap koi bhi topic daalo, depth select karo (**Quick, Standard, ya Deep**), aur filters lagao. Backend par mera custom **Python `asyncio` agent** sabse pehle research plan banata hai, **Tavily** ke through multiple web searches **concurrently** chalata hai, missing evidence ke liye **adaptive gap-check** karta hai, aur **Gemini** ka live reasoning aur report **SSE ke through real-time** stream karta hai.  
>  
> Done hone par aap report ko clickable citations, Mermaid diagrams, aur Chart.js graphs ke saath read kar sakte ho, ek click me **PDF ya Word (`.docx`)** export kar sakte ho, public link share kar sakte ho, aur **Neon PostgreSQL Sync Key** se phone aur laptop ki research history merge bhi kar sakte ho.  
>  
> Full open-source code GitHub par live hai — link description / bio me hai!"
