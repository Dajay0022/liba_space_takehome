from .SmartRecruitersBase import SmartRecruitersBase

class VisaSpider(SmartRecruitersBase):
    name = "Visa"
    company_name = "Visa"
    company_identifier = "Visa"  # Case-sensitive API slug

class PlaidSpider(SmartRecruitersBase):
    name = "Plaid"
    company_name = "Plaid"
    company_identifier = "Plaid"

class BoschSpider(SmartRecruitersBase):
    name = "Bosch"
    company_name = "Bosch"
    company_identifier = "BoschGroup"