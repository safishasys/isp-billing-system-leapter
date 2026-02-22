/* NuxBill — Main JS (Phase 2 Skeleton) */
/* Full interactivity in Phase 4 (Stylize) */

document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss flash messages after 5 seconds
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(function(flash) {
        setTimeout(function() {
            flash.style.opacity = '0';
            flash.style.transform = 'translateX(100%)';
            setTimeout(function() { flash.remove(); }, 300);
        }, 5000);
    });
});
