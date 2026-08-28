import scrapy

class SmartRecruitersBase(scrapy.Spider):
    company_name = ""
    company_identifier = ""

    def start_requests(self):
        url = f"https://api.smartrecruiters.com/v1/companies/{self.company_identifier}/postings"
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        yield scrapy.Request(url=url, headers=headers, callback=self.parse)

    def parse(self, response):
        data = response.json()
        postings = data.get("content", [])

        # Debug log to verify payload structure
        self.logger.info(f"===> API RESPONSE KEYS: {list(data.keys())}")
        self.logger.info(f"===> TOTAL POSTINGS RETURNED: {len(postings)}")

        for job in postings:
            location = job.get("location", {}) or {}
            city = location.get("city", "")
            region = location.get("region", "")
            country = location.get("country", "")
            
            location_parts = [p for p in [city, region, country] if p]
            city_state = ", ".join(location_parts)

            department = job.get("department") or {}
            category_name = department.get("label", "") if isinstance(department, dict) else ""

            type_of_emp = job.get("typeOfEmployment") or {}
            details_job = type_of_emp.get("label", "") if isinstance(type_of_emp, dict) else ""

            yield {
                "internalType": "ATS_API",
                "category_name": category_name,
                "company_name": self.company_name,
                "job_title": job.get("name", ""),
                "job_href": f"https://jobs.smartrecruiters.com/{self.company_identifier}/{job.get('id')}",
                "job_city_des": city_state,
                "details_job": details_job
            }