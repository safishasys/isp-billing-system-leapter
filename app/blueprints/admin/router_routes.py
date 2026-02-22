"""
Admin Router Management Routes
"""

from flask import render_template, request, flash, redirect, url_for
from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.models.router import Router
from app.services.auth import AuthService # For encrypting router password (Fernet)
from app.utils.crypto import Crypto
from app.extensions import db

@admin_bp.route("/routers")
@admin_required
def routers_list():
    """List all routers."""
    routers = Router.query.all()
    return render_template("admin/routers.html", routers=routers)

@admin_bp.route("/routers/add", methods=["POST"])
@admin_required
def router_add():
    """Add a new router."""
    try:
        name = request.form.get("name")
        ip_address = request.form.get("ip_address")
        username = request.form.get("username")
        password = request.form.get("password")
        
        # Encrypt password using Fernet (Crypto util)
        # Note: Router model stores encrypted password
        encrypted_pw = Crypto.encrypt(password)
        
        router = Router(
            name=name,
            ip_address=ip_address,
            username=username,
            password=encrypted_pw,
            status="Offline", # Default
            enabled=True
        )
        
        db.session.add(router)
        db.session.commit()
        flash(f"Router {name} added.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding router: {str(e)}", "error")
        
    return redirect(url_for("admin.routers_list"))

@admin_bp.route("/routers/delete/<int:id>", methods=["POST"])
@admin_required
def router_delete(id):
    """Delete a router."""
    router = Router.query.get_or_404(id)
    try:
        db.session.delete(router)
        db.session.commit()
        flash(f"Router {router.name} deleted.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting router: {str(e)}", "error")
        
    return redirect(url_for("admin.routers_list"))

@admin_bp.route("/routers/script/<int:id>")
@admin_required
def router_script(id):
    """Generate MikroTik onboarding script."""
    router = Router.query.get_or_404(id)
    server_ip = request.host.split(":")[0]  # Get server IP
    
    # Decrypt password
    try:
        password = Crypto.decrypt(router.password)
    except:
        password = router.password
        
    script_content = render_template(
        "admin/scripts/mikrotik_setup.rsc",
        router=router,
        password=password,
        server_ip=server_ip,
        radius_secret="testing123" 
    )
    
    from flask import Response
    return Response(
        script_content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment;filename={router.name}_setup.rsc"}
    )
