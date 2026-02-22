Found 1 tools on the endpoint:

### [isp_billing_system_with_gifting_mechanism]
**Description:** This document defines the logic for an ISP billing system that handles both standard customer payments and a "Pay for a Friend" gifting feature. It outlines the decision flow, data inputs, validation checks, and outputs for processing payments, activating services, and managing loyalty points, ensuring that gift payments are correctly attributed to the recipient.

**Variables:**
- `payer_customer_id` [string] (Required): The unique identifier for the customer making the payment.
- `recipient_customer_id` [string] (Required): The unique identifier for the friend receiving the gifted service (NULL if personal).
- `is_gift_payment` [boolean] (Required): Flag indicating if this is a gift payment.
- `plan_id` [string] (Required): The unique identifier for the internet plan being purchased.
- `plan_price` [number] (Required): The price of the selected internet plan in KES.
- `plan_type` [string] (Required): The duration of the internet plan. Allowed options are [daily, weekly, monthly]
- `payment_method` [string] (Required): The method used for payment. Allowed options are [mpesa, voucher, cash]
- `payer_phone` [string] (Required): The registered phone number of the payer.
- `recipient_phone` [string] (Required): The registered phone number of the recipient.
- `gift_message` [string] (Required): An optional personal message from the payer to the recipient.

