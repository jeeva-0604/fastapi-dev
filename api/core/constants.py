import json

# PDF_LOCO_URL = 'http://127.0.0.1:8080/api/static/images/products/icon.png'
# INVOICE_SIGNATURE_URL = 'http://127.0.0.1:8080/api/static/images/products/signature.png'
# ADDRESS_URL = 'http://127.0.0.1:8080/api/static/images/products/address.png'
# Instagram_Icon_Url = 'http://127.0.0.1:8080/api/static/images/products/instagram.png'
# Facebook_Icon_Url = 'http://127.0.0.1:8080/api/static/images/products/facebook.png'
# Twitter_Icon_Url = 'http://127.0.0.1:8080/api/static/images/products/twitter.png'
# Qr_Code_Url = 'http://127.0.0.1:8080/api/static/images/products/qr_code.png'

PDF_LOCO_URL = 'http://cloud-hospital.com/api/static/images/products/icon.png'
INVOICE_SIGNATURE_URL = 'http://cloud-hospital.com/api/static/images/products/signature.png'
ADDRESS_URL = 'http://cloud-hospital.com/api/static/images/products/address.png'
Instagram_Icon_Url = 'http://cloud-hospital.com/api/static/images/products/instagram.png'
Facebook_Icon_Url = 'http://cloud-hospital.com/api/static/images/products/facebook.png'
Twitter_Icon_Url = 'http://cloud-hospital.com/api/static/images/products/twitter.png'
Qr_Code_Url = 'http://cloud-hospital.com/api/static/images/products/qr_code.png'

SUPPLIER_GL_MAPPING_METADATA = {
    "controls": [
        {
            "datatype": "integer",
            "columnname": "gl_purchase_account",
            "value": 4,
            "description": "GL ID for pharmacy purchases"
        },
        {
            "datatype": "integer",
            "columnname": "gl_payable_account",
            "value": 3,
            "description": "GL ID for accounts payable"
        },
        {
            "datatype": "integer",
            "columnname": "gl_debitnote_account",
            "value": 6,
            "description": "GL ID for supplier returns"
        },
        {
            "datatype": "integer",
            "columnname": "gl_inputgst_account",
            "value": 18,
            "description": "GL ID for input GST on purchases"
        },
        {
            "datatype": "integer",
            "columnname": "gl_advance_account",
            "value": 19,
            "description": "GL ID for supplier advances"
        },
        {
            "datatype": "integer",
            "columnname": "gl_discount_account",
            "value": 20,
            "description": "GL ID for discounts or rebates from suppliers"
        },
        {
            "datatype": "integer",
            "columnname": "gl_payment_mode",
            "value": 2,
            "description": "Default GL ID for payment mode (e.g., bank)"
        }
    ]
}

MEMBERSHIP_FEE = 0
SHARE_CAPITAL = 100
INSURANCE_FEE = 300

CASH_LEDGER_CODE = "1101"
BANK_LEDGER_CODE = ["1102", "1103"]
SHARE_CAPITAL_CODE = "3100"
INSURANCE_CODE = "2104"