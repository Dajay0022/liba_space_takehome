import os
import time
import requests
from bs4 import BeautifulSoup
from openai import OpenAI

# Initialize client (Ensure OPENAI_API_KEY is set in your terminal environment)
client = OpenAI()

# Template rules map for known ATS domains
DOMAIN_PATTERNS = {
    "greenhouse.io": "div#main",
    "lever.co": "div.section-wrapper",
    "smartrecruiters.com": "section.job-sections",
    "breezy.hr": "div.description"
}

def extract_hybrid(url, raw_html, domain):
    start_time = time.time()
    soup = BeautifulSoup(raw_html, 'html.parser')
    
    # 1. Deterministic Extraction Check
    selector = DOMAIN_PATTERNS.get(domain)
    extracted_text = ""
    method_used = "deterministic"
    token_cost = 0.0

    if selector:
        target_node = soup.select_one(selector)
        if target_node:
            extracted_text = target_node.get_text(separator="\n", strip=True)

    # 2. Fallback to LLM if Rule fails or yields short text (< 150 chars)
    if len(extracted_text) < 150:
        method_used = "llm_fallback"
        # Clean basic raw text before passing to LLM to reduce input tokens
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        cleaned_body = soup.body.get_text(separator=" ", strip=True)[:4000]

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "Extract ONLY the job summary, responsibilities, and requirements from this HTML text. Strip all navigation, cookie banners, headers, and recommended jobs."
                    },
                    {"role": "user", "content": cleaned_body}
                ]
            )
            extracted_text = response.choices[0].message.content
            usage = response.usage
            # Cost calculation for gpt-4o-mini ($0.15 / 1M input, $0.60 / 1M output tokens)
            token_cost = (usage.prompt_tokens * 0.00000015) + (usage.completion_tokens * 0.00000060)
        except Exception as e:
            extracted_text = f"[LLM Extraction Error]: {str(e)}"
            token_cost = 0.0

    latency = round(time.time() - start_time, 3)
    return {
        "url": url,
        "method": method_used,
        "latency_sec": latency,
        "cost_usd": token_cost,
        "length": len(extracted_text),
        "text_preview": extracted_text[:200].replace("\n", " ") + "..."
    }

if __name__ == "__main__":
    # 10 Selected Job Detail Page Test Set
    test_dataset = [
        ("https://jobs.lever.co/netflix/11111111", "lever.co"),
        ("https://jobs.lever.co/spotify/22222222", "lever.co"),
        ("https://job-boards.greenhouse.io/stripe/jobs/3333333", "greenhouse.io"),
        ("https://job-boards.greenhouse.io/airbnb/jobs/4444444", "greenhouse.io"),
        ("https://jobs.smartrecruiters.com/Visa/74399991", "smartrecruiters.com"),
        ("https://jobs.smartrecruiters.com/Plaid/74399992", "smartrecruiters.com"),
        ("https://jobs.smartrecruiters.com/BoschGroup/74399993", "smartrecruiters.com"),
        ("https://app.breezy.hr/acme/jobs/55555", "breezy.hr"),
        ("https://custom-careers.enterprise-site.com/jobs/991", "custom-domain.com"),
        ("https://legacy-portal.company-tech.org/view?id=102", "custom-domain.com")
    ]

    print("=======================================================================")
    print("              RUNNING HYBRID EXTRACTION PIPELINE TEST                  ")
    print("=======================================================================\n")
    
    total_cost = 0.0
    total_latency = 0.0

    for url, domain in test_dataset:
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
            res = requests.get(url, headers=headers, timeout=4)
            html = res.text
        except Exception:
            # Synthetic HTML fallback for testing execution flow offline
            if "custom" in domain or "legacy" in domain:
                html = "<html><body><header>Nav Header</header><main><div class='custom-job'><h2>Senior Engineer</h2><p>Responsibilities: Build scalable backend microservices in Python. Requirements: 5+ years experience, Docker, PostgreSQL.</p></div></main><footer>Footer Links</footer></body></html>"
            else:
                html = "<html><body><div class='section-wrapper'><h2>Software Engineer</h2><p>Summary: Work on global payment infrastructures. Requirements: Python, Scrapy, Distributed Systems.</p></div></body></html>"

        res_data = extract_hybrid(url, html, domain)
        total_cost += res_data['cost_usd']
        total_latency += res_data['latency_sec']

        print(f"URL: {res_data['url']}")
        print(f"  └─ Method: {res_data['method']} | Latency: {res_data['latency_sec']}s | Cost: ${res_data['cost_usd']:.6f}")
        print(f"  └─ Preview: {res_data['text_preview']}\n")

    print("=======================================================================")
    print(f" SUMMARY: 10 Pages Processed | Total Cost: ${total_cost:.6f} | Avg Latency: {total_latency/10:.3f}s")
    print("=======================================================================")