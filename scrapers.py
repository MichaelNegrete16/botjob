import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone, timedelta

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}

NEGATIVE_KEYWORDS = [
    "senior staff", "staff engineer", "principal", "director",
    "lead architect", "vp ", "head of",
]

# Default keywords used when no user-specific keywords are provided
_active_keywords: list[str] = []
_max_hours: int = 24


def set_keywords(keywords: list[str]):
    """Set the active keywords for the current search."""
    global _active_keywords
    _active_keywords = [k.lower() for k in keywords] if keywords else []


def set_max_hours(hours: int):
    """Set the max age filter for jobs."""
    global _max_hours
    _max_hours = hours


def matches_keywords(text: str) -> bool:
    text_lower = text.lower()
    if not _active_keywords:
        return True  # No filter = include all
    return any(kw in text_lower for kw in _active_keywords)


def is_too_senior(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in NEGATIVE_KEYWORDS)


def is_recent(date_str: str, fmt: str = None, max_hours: int = None) -> bool:
    """Check if a date string is within the last max_hours hours."""
    if max_hours is None:
        max_hours = _max_hours
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=max_hours)
    try:
        if fmt:
            dt = datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc)
        else:
            # Try ISO format
            date_str = date_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(date_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        return dt >= cutoff
    except Exception:
        return True  # If we can't parse, include it


def is_recent_epoch(epoch: int, max_hours: int = None) -> bool:
    """Check if an epoch timestamp is within the last max_hours hours."""
    if max_hours is None:
        max_hours = _max_hours
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=max_hours)
    try:
        dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
        return dt >= cutoff
    except Exception:
        return True


# ── WeWorkRemotely ──────────────────────────────────────────────
# No date info in listing page, but the page shows most recent first.
# We limit to top 10 which are typically from the last day or two.

WWR_CATEGORIES = {
    "dev": "remote-front-end-programming-jobs",
    "design": "remote-design-jobs",
    "marketing": "remote-marketing-jobs",
    "data": "remote-full-stack-programming-jobs",
    "devops": "remote-devops-sysadmin-jobs",
    "product": "remote-product-jobs",
    "writing": "remote-copywriting-jobs",
    "support": "remote-customer-support-jobs",
    "sales": "remote-sales-jobs",
    "other": "remote-jobs",
}


def scrape_weworkremotely() -> list[dict]:
    jobs = []
    cat = WWR_CATEGORIES.get(_active_area, "remote-front-end-programming-jobs")
    url = f"https://weworkremotely.com/categories/{cat}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        listings = soup.select("li.feature, li.new")
        for item in listings[:15]:
            link_tag = item.select_one("a.listing-link--unlocked, a[href*='/remote-jobs/']")
            if not link_tag:
                continue
            # New HTML structure
            title_el = link_tag.select_one(".new-listing__header__title__text")
            company_el = link_tag.select_one(".new-listing__company-name")
            # Fallback to old structure
            if not title_el:
                title_el = link_tag.select_one(".title")
            if not company_el:
                company_el = link_tag.select_one(".company")
            if not title_el:
                continue
            title_text = title_el.get_text(strip=True)
            company_text = company_el.get_text(strip=True) if company_el else "N/A"
            job_url = "https://weworkremotely.com" + link_tag["href"]
            if matches_keywords(title_text) and not is_too_senior(title_text):
                jobs.append({
                    "title": title_text,
                    "company": company_text,
                    "url": job_url,
                    "source": "WWR",
                    "location": "Remote",
                })
    except Exception as e:
        print(f"[ERROR] WeWorkRemotely: {e}")
    return jobs


# ── Remotive (API) — has publication_date ───────────────────────

REMOTIVE_CATEGORIES = {
    "dev": "software-dev",
    "design": "design",
    "marketing": "marketing",
    "data": "data",
    "devops": "devops-sysadmin",
    "product": "product",
    "writing": "writing",
    "support": "customer-support",
    "sales": "sales",
    "other": "all-others",
}

_active_area: str = "dev"


def set_area(area: str):
    global _active_area
    _active_area = area


def scrape_remotive() -> list[dict]:
    jobs = []
    category = REMOTIVE_CATEGORIES.get(_active_area, "software-dev")
    url = f"https://remotive.com/api/remote-jobs?category={category}&limit=50"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        data = resp.json()
        for job in data.get("jobs", []):
            pub_date = job.get("publication_date", "")
            if pub_date and not is_recent(pub_date):
                continue

            title = job.get("title", "")
            tags = " ".join(job.get("tags", []))
            searchable = f"{title} {tags}".lower()
            if matches_keywords(searchable) and not is_too_senior(title):
                jobs.append({
                    "title": title,
                    "company": job.get("company_name", "N/A"),
                    "url": job.get("url", ""),
                    "source": "Remotive",
                    "salary": job.get("salary", ""),
                    "location": job.get("candidate_required_location", "Anywhere"),
                })
    except Exception as e:
        print(f"[ERROR] Remotive: {e}")
    return jobs


# ── RemoteOK (API) — has epoch field ───────────────────────────

REMOTEOK_TAGS = {
    "dev": "dev",
    "design": "design",
    "marketing": "marketing",
    "data": "data",
    "devops": "devops",
    "product": "product",
    "writing": "writing",
    "support": "support",
    "sales": "sales",
    "other": "",
}


def scrape_remoteok() -> list[dict]:
    jobs = []
    tag = REMOTEOK_TAGS.get(_active_area, "")
    url = f"https://remoteok.com/api?tag={tag}" if tag else "https://remoteok.com/api"
    try:
        resp = requests.get(url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
        data = resp.json()
        for job in data:
            if not isinstance(job, dict) or not job.get("position"):
                continue

            epoch = job.get("epoch", 0)
            if epoch and not is_recent_epoch(epoch):
                continue

            title = job.get("position", "")
            tags = " ".join(job.get("tags", []))
            searchable = f"{title} {tags}".lower()
            if matches_keywords(searchable) and not is_too_senior(title):
                jobs.append({
                    "title": title,
                    "company": job.get("company", "N/A"),
                    "url": job.get("url", ""),
                    "source": "RemoteOK",
                    "salary": f"${job.get('salary_min', '?')} - ${job.get('salary_max', '?')}",
                    "location": job.get("location", "Remote"),
                })
    except Exception as e:
        print(f"[ERROR] RemoteOK: {e}")
    return jobs


# ── Torre.ai (Colombia) ────────────────────────────────────────

def scrape_torre() -> list[dict]:
    jobs = []
    search_term = _active_keywords[0] if _active_keywords else "developer"
    url = "https://search.torre.co/opportunities/_search/"
    payload = {
        "keyword": search_term,
        "offset": 0,
        "size": 30,
    }
    try:
        resp = requests.post(url, json=payload,
            headers={**HEADERS, "Content-Type": "application/json", "Accept": "application/json"},
            timeout=15)
        data = resp.json()
        results = data.get("results", []) if isinstance(data, dict) else data

        for item in results:
            title = item.get("objective", item.get("title", ""))
            org = item.get("organizations", [])
            company = org[0].get("name", "N/A") if org else "N/A"
            slug = item.get("slug", item.get("id", ""))
            job_url = f"https://torre.ai/jobs/{slug}" if slug else ""
            compensation = item.get("compensation", {}) or {}
            salary = ""
            if compensation:
                min_a = compensation.get("minAmount", "")
                max_a = compensation.get("maxAmount", "")
                cur = compensation.get("currency", "USD")
                if min_a or max_a:
                    salary = f"{cur} {min_a}-{max_a}"

            remote = item.get("remote", item.get("locations", []))
            is_remote = bool(remote) if isinstance(remote, bool) else "remote" in str(remote).lower()

            if title and matches_keywords(title) and not is_too_senior(title):
                jobs.append({
                    "title": title,
                    "company": company,
                    "url": job_url,
                    "source": "Torre.ai",
                    "salary": salary,
                    "location": "Remote" if is_remote else "Colombia",
                })
    except Exception as e:
        print(f"[ERROR] Torre: {e}")
    return jobs


# ── Glassdoor Colombia ─────────────────────────────────────────
# Add fromAge=1 parameter to get only last 24h

def scrape_glassdoor_co(query: str = "developer") -> list[dict]:
    """Glassdoor blocks scraping with captcha/403. Returns empty.
    Kept as placeholder in case they open up later."""
    return []


# ── LinkedIn Colombia — f_TPR=r86400 = last 24h ───────────────

def _parse_linkedin_cards(soup, apply_type: str) -> list[dict]:
    """Parse LinkedIn job cards from HTML soup."""
    jobs = []
    cards = soup.select(".base-card, .job-search-card")
    for card in cards[:20]:
        title_el = card.select_one(".base-search-card__title, h3")
        company_el = card.select_one(".base-search-card__subtitle, h4")
        link_el = card.select_one("a.base-card__full-link, a[href*='linkedin.com/jobs']")
        location_el = card.select_one(".job-search-card__location")
        time_el = card.select_one("time")
        if title_el:
            title_text = title_el.get_text(strip=True)
            company_text = company_el.get_text(strip=True) if company_el else "N/A"
            href = link_el["href"] if link_el else ""
            loc = location_el.get_text(strip=True) if location_el else "Colombia"
            posted = time_el.get_text(strip=True) if time_el else ""
            if matches_keywords(title_text) and not is_too_senior(title_text):
                jobs.append({
                    "title": title_text,
                    "company": company_text,
                    "url": href,
                    "source": "LinkedIn CO",
                    "location": loc,
                    "apply_type": apply_type,
                    "posted": posted,
                })
    return jobs


def scrape_linkedin_co(query: str = "developer") -> list[dict]:
    jobs = []
    q = query.replace(" ", "+")
    base_url = (
        f"https://co.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
        f"?keywords={q}+Remote&location=Colombia&start=0&f_TPR=r{_max_hours * 3600}"
    )

    # First: Easy Apply jobs
    try:
        resp = requests.get(f"{base_url}&f_AL=true", headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        easy_jobs = _parse_linkedin_cards(soup, "⚡ Easy Apply")
        easy_urls = {j["url"] for j in easy_jobs}
        jobs.extend(easy_jobs)
    except Exception as e:
        print(f"[ERROR] LinkedIn Easy Apply: {e}")
        easy_urls = set()

    # Second: All jobs (mark non-easy-apply as external)
    try:
        resp = requests.get(base_url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        all_jobs = _parse_linkedin_cards(soup, "🔗 Link externo")
        for job in all_jobs:
            if job["url"] not in easy_urls:
                jobs.append(job)
    except Exception as e:
        print(f"[ERROR] LinkedIn All: {e}")

    return jobs


# ── Himalayas (API) — has publishedDate ────────────────────────

def scrape_himalayas() -> list[dict]:
    jobs = []
    url = "https://himalayas.app/jobs/api?limit=50&categories=engineering"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        data = resp.json()
        for job in data.get("jobs", []):
            pub_date = job.get("publishedDate", job.get("pubDate", ""))
            if pub_date and not is_recent(str(pub_date)):
                continue

            title = job.get("title", "")
            searchable = f"{title} {job.get('description', '')}".lower()[:500]
            if matches_keywords(searchable) and not is_too_senior(title):
                salary_parts = []
                cur = job.get("salaryCurrency", "")
                smin = job.get("salaryMin", "")
                smax = job.get("salaryMax", "")
                if cur or smin or smax:
                    salary_parts = [s for s in [cur, str(smin), "-", str(smax)] if s]
                salary = " ".join(salary_parts) if salary_parts else ""

                jobs.append({
                    "title": title,
                    "company": job.get("companyName", "N/A"),
                    "url": f"https://himalayas.app/jobs/{job.get('slug', '')}",
                    "source": "Himalayas",
                    "salary": salary,
                    "location": ", ".join(job.get("locations", ["Remote"])),
                })
    except Exception as e:
        print(f"[ERROR] Himalayas: {e}")
    return jobs


# ── GetOnBoard (LATAM) — has published_at ──────────────────────

def scrape_getonboard() -> list[dict]:
    jobs = []
    search_term = _active_keywords[0] if _active_keywords else "developer"
    url = f"https://www.getonbrd.com/api/v0/search/jobs?query={search_term}&country_id=colombia&remote=true&per_page=20"
    try:
        resp = requests.get(url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
        data = resp.json()
        for item in data.get("data", []):
            attrs = item.get("attributes", {})

            pub_at = attrs.get("published_at", "")
            if pub_at:
                # published_at is usually epoch
                try:
                    if not is_recent_epoch(int(pub_at)):
                        continue
                except (ValueError, TypeError):
                    if not is_recent(str(pub_at)):
                        continue

            title = attrs.get("title", "")
            company_name = attrs.get("company", {}).get("data", {}).get("attributes", {}).get("name", "N/A")
            slug = item.get("id", "")
            job_url = f"https://www.getonbrd.com/jobs/{slug}" if slug else ""
            min_salary = attrs.get("min_salary", "")
            max_salary = attrs.get("max_salary", "")
            salary = f"${min_salary} - ${max_salary}" if min_salary else ""
            if title and not is_too_senior(title):
                jobs.append({
                    "title": title,
                    "company": company_name,
                    "url": job_url,
                    "source": "GetOnBoard",
                    "salary": salary,
                    "location": "Colombia / Remote",
                })
    except Exception as e:
        print(f"[ERROR] GetOnBoard: {e}")
    return jobs


# ── Main ───────────────────────────────────────────────────────

def scrape_all() -> list[dict]:
    all_jobs = []
    scrapers = [
        ("WeWorkRemotely", scrape_weworkremotely),
        ("Remotive", scrape_remotive),
        ("RemoteOK", scrape_remoteok),
        ("Torre.ai", scrape_torre),
        ("LinkedIn CO", scrape_linkedin_co),
        ("Glassdoor CO", scrape_glassdoor_co),
        ("Himalayas", scrape_himalayas),
        ("GetOnBoard", scrape_getonboard),
    ]
    for name, scraper in scrapers:
        print(f"[INFO] Scraping {name}...")
        jobs = scraper()
        print(f"[INFO] {name}: {len(jobs)} (last 24h)")
        all_jobs.extend(jobs)

    print(f"\n[TOTAL] {len(all_jobs)} ofertas recientes")
    return all_jobs
