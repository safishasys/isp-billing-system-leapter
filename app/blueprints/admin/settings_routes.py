"""
Settings Routes
Manage System Configuration (Company Name, Localization, Theme, Hotspot).
"""

import os
import json
from flask import render_template, request, flash, redirect, url_for, current_app
from werkzeug.utils import secure_filename
from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.models.app_config import AppConfig

@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings_page():
    """System Settings Page."""
    if request.method == "POST":
        # Process form data
        data = request.form.to_dict()
        
        # We iterate over known settings to save them
        known_keys = [
            "CompanyName", "CompanyAddress", "CompanyPhone", "CompanyEmail",
            "Currency", "Timezone",
            "ThemeColor", "ThemeMode",
            "InvoicePrefix", "TaxRate",
            "MPESA_ENV", "MPESA_CONSUMER_KEY", "MPESA_CONSUMER_SECRET", 
            "MPESA_PASSKEY", "MPESA_SHORTCODE", "MPESA_CALLBACK_BASE_URL",
            "SMS_PROVIDER", "SMS_API_KEY", "SMS_USERNAME", "SMS_SENDER_ID",
            "MAIL_SERVER", "MAIL_PORT", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_USE_TLS", "MAIL_DEFAULT_SENDER",
            "HotspotPrefix", "HotspotTemplate", "CaptiveLang", "PruneInactiveDays", "RedirectUrl", "HotspotInstructions", "HotspotBgImage",
            "RADIUS_ENABLED"
        ]
        
        try:
            # 1. Handle File Upload (HotspotBgImage)
            if 'HotspotBgImage' in request.files:
                file = request.files['HotspotBgImage']
                if file and file.filename:
                    filename = secure_filename(file.filename)
                    # Save to static/img/hotspot
                    upload_folder = os.path.join(current_app.static_folder, 'img', 'hotspot')
                    os.makedirs(upload_folder, exist_ok=True)
                    file.save(os.path.join(upload_folder, filename))
                    # Update config value
                    AppConfig.set_value("HotspotBgImage", f"img/hotspot/{filename}")

            # 2. Handle Instructions (Dynamic List) -> JSON
            # Expecting arrays: instruction_step[], instruction_text[]
            steps = request.form.getlist('instruction_step[]')
            texts = request.form.getlist('instruction_text[]')
            
            instructions_list = []
            if steps:
                for s, t in zip(steps, texts):
                    if t.strip(): # Only add if text is present
                        instructions_list.append({"step": s, "text": t})
            
            # Always save, even if empty (to allow clearing)
            AppConfig.set_value("HotspotInstructions", json.dumps(instructions_list))

            # 3. Save Standard Keys
            for key in known_keys:
                if key in data and key != "HotspotBgImage" and key != "HotspotInstructions":
                    AppConfig.set_value(key, data[key])
            
            flash("Settings updated successfully.", "success")
        except Exception as e:
            flash(f"Error saving settings: {str(e)}", "error")
            
        return redirect(url_for("admin.settings_page"))
        
    # GET: Fetch all current settings
    config = AppConfig.get_all_as_dict()
    
    # Defaults if missing
    defaults = {
        "CompanyName": "NuxBill Wi-Fi",
        "Currency": "KES",
        "ThemeColor": "#ff6b00",
        "ThemeMode": "dark",
        "InvoicePrefix": "INV-",
        "TaxRate": "0",
        "HotspotTemplate": "Simple",
        "CaptiveLang": "en",
        "PruneInactiveDays": "30",
        "HotspotInstructions": '[]'
    }
    
    # Merge defaults into config (if key missing)
    for k, v in defaults.items():
        if k not in config:
            config[k] = v
            
    # Parse instructions for template
    try:
        config['parsed_instructions'] = json.loads(config.get('HotspotInstructions', '[]'))
    except:
        config['parsed_instructions'] = []
            
    return render_template("admin/settings.html", config=config)
