(function (global) {
    'use strict';

    const TOAST_STORAGE_KEY = 'gfpl_pending_toast';
    const ICON_MAP = {
        success: '✓',
        error: '!',
        warning: '⚠',
        info: 'i',
    };
    const TITLE_MAP = {
        success: 'Success',
        error: 'Validation / Action Error',
        warning: 'Warning',
        info: 'Notification',
    };

    function escapeHtml(str) {
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function getCookie(name) {
        const value = '; ' + document.cookie;
        const parts = value.split('; ' + name + '=');
        if (parts.length === 2) return parts.pop().split(';').shift();
        return '';
    }

    function showToast(message, type = 'info', duration = 4500, customTitle = '') {
        const container = document.getElementById('toastContainer');
        if (!container || !message) return;

        const normalizedType = ['success', 'error', 'warning', 'info'].includes(type) ? type : 'info';
        const toast = document.createElement('div');
        toast.className = `toast-item toast-${normalizedType}`;
        toast.setAttribute('role', 'status');

        const title = customTitle || TITLE_MAP[normalizedType];
        const icon = ICON_MAP[normalizedType];

        toast.innerHTML = `
            <span class="toast-icon" aria-hidden="true">${icon}</span>
            <div class="toast-content">
                <div class="toast-title">${escapeHtml(title)}</div>
                <div class="toast-message">${escapeHtml(message)}</div>
            </div>
            <button type="button" class="toast-close" aria-label="Dismiss notification">&times;</button>
            <div class="toast-progress" style="animation-duration: ${duration}ms;"></div>
        `;

        let timerId = null;
        let remaining = duration;
        let startedAt = Date.now();

        function dismiss() {
            if (toast.classList.contains('is-closing')) return;
            clearTimeout(timerId);
            toast.classList.add('is-closing');
            setTimeout(() => toast.remove(), 200);
        }

        toast.querySelector('.toast-close').addEventListener('click', dismiss);

        toast.addEventListener('mouseenter', () => {
            clearTimeout(timerId);
            remaining -= Date.now() - startedAt;
        });

        toast.addEventListener('mouseleave', () => {
            startedAt = Date.now();
            timerId = setTimeout(dismiss, Math.max(800, remaining));
        });

        container.appendChild(toast);
        timerId = setTimeout(dismiss, duration);
    }

    function queueToastAfterReload(message, type = 'success', title = '') {
        try {
            sessionStorage.setItem(
                TOAST_STORAGE_KEY,
                JSON.stringify({ message, type, title })
            );
        } catch (_err) {
            // Ignore storage errors in restricted environments
        }
    }

    function openModal(id) {
        const el = document.getElementById(id);
        if (!el) return;
        el.classList.add('is-open');
        el.setAttribute('aria-hidden', 'false');
    }

    function closeModal(id) {
        const el = document.getElementById(id);
        if (!el) return;
        el.classList.remove('is-open');
        el.setAttribute('aria-hidden', 'true');
    }

    function clearErrorBox(boxId) {
        const box = document.getElementById(boxId);
        if (!box) return;
        box.innerHTML = '';
        box.classList.remove('is-visible');
    }

    function clearFieldHighlights(form) {
        if (!form) return;
        form.querySelectorAll('.is-invalid').forEach((el) => el.classList.remove('is-invalid'));
    }

    function highlightInvalidFields(form, errors) {
        if (!form || !errors || typeof errors !== 'object' || Array.isArray(errors)) return;
        let focused = false;
        Object.keys(errors).forEach((field) => {
            const el = form.querySelector(`[name="${field}"]`);
            if (el) {
                el.classList.add('is-invalid');
                if (!focused) {
                    el.focus();
                    focused = true;
                }
            }
        });
    }

    function showErrorBox(boxId, errors, form = null) {
        const box = document.getElementById(boxId);
        if (!box) return;
        let items = [];
        if (Array.isArray(errors)) {
            items = errors;
        } else if (typeof errors === 'object' && errors !== null) {
            Object.entries(errors).forEach(([field, msgs]) => {
                const label = field === '__all__' ? '' : field.replace(/_/g, ' ') + ': ';
                (Array.isArray(msgs) ? msgs : [msgs]).forEach((m) => {
                    items.push(label + m);
                });
            });
            highlightInvalidFields(form, errors);
        } else if (errors) {
            items = [String(errors)];
        }
        box.innerHTML = items.map((msg) => `<div>&bull; ${escapeHtml(msg)}</div>`).join('');
        box.classList.add('is-visible');
        box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function setButtonLoading(btn, isLoading, loadingText = 'Processing...') {
        if (!btn) return;
        if (isLoading) {
            btn.dataset.origText = btn.textContent;
            btn.textContent = loadingText;
            btn.disabled = true;
            btn.classList.add('is-loading');
        } else {
            if (btn.dataset.origText) btn.textContent = btn.dataset.origText;
            btn.disabled = false;
            btn.classList.remove('is-loading');
        }
    }

    // Initialize global listeners on DOM ready
    document.addEventListener('DOMContentLoaded', () => {
        // Replay queued toast after reload
        try {
            const raw = sessionStorage.getItem(TOAST_STORAGE_KEY);
            if (raw) {
                sessionStorage.removeItem(TOAST_STORAGE_KEY);
                const parsed = JSON.parse(raw);
                if (parsed && parsed.message) {
                    showToast(parsed.message, parsed.type || 'success', 4500, parsed.title || '');
                }
            }
        } catch (_err) {
            // Ignore parse errors
        }

        // Convert Django server-rendered flash messages into animated pop-up toasts
        document.querySelectorAll('#djangoFlashMessages [data-flash-msg]').forEach((el) => {
            const msg = el.getAttribute('data-flash-msg');
            const tags = el.getAttribute('data-flash-tags') || 'info';
            let type = 'info';
            if (tags.includes('error') || tags.includes('danger')) type = 'error';
            else if (tags.includes('success')) type = 'success';
            else if (tags.includes('warning')) type = 'warning';
            showToast(msg, type, 5000);
        });

        // Password show/hide toggle buttons
        document.addEventListener('click', (e) => {
            const toggle = e.target.closest('.btn-toggle-pwd');
            if (!toggle) return;
            const wrap = toggle.closest('.password-input-wrap');
            const input = wrap ? wrap.querySelector('input') : null;
            if (!input) return;
            const isHidden = input.type === 'password';
            input.type = isHidden ? 'text' : 'password';
            toggle.textContent = isHidden ? 'Hide' : 'Show';
        });

        // Modal close wiring
        document.querySelectorAll('[data-close-modal]').forEach((btn) => {
            btn.addEventListener('click', () => closeModal(btn.getAttribute('data-close-modal')));
        });

        document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
            backdrop.addEventListener('click', (e) => {
                if (e.target === backdrop) closeModal(backdrop.id);
            });
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                document.querySelectorAll('.modal-backdrop.is-open').forEach((m) => closeModal(m.id));
            }
        });

        // Download buttons pop-up feedback
        document.querySelectorAll('[data-download-toast]').forEach((link) => {
            link.addEventListener('click', () => {
                const msg = link.getAttribute('data-download-toast');
                showToast(msg, 'info', 3500, 'Download Started');
            });
        });

        // Back-to-top button
        const topBtn = document.getElementById('backToTopBtn');
        if (topBtn) {
            window.addEventListener('scroll', () => {
                topBtn.classList.toggle('is-visible', window.scrollY > 320);
            }, { passive: true });
            topBtn.addEventListener('click', () => {
                window.scrollTo({ top: 0, behavior: 'smooth' });
            });
        }

        // Mobile left sidebar drawer toggle
        const sidebar = document.getElementById('appSidebar');
        const backdrop = document.getElementById('sidebarBackdrop');
        const mobileToggle = document.getElementById('sidebarMobileToggle');
        if (sidebar && backdrop && mobileToggle) {
            mobileToggle.addEventListener('click', () => {
                sidebar.classList.toggle('is-mobile-open');
                backdrop.classList.toggle('is-open');
            });
            backdrop.addEventListener('click', () => {
                sidebar.classList.remove('is-mobile-open');
                backdrop.classList.remove('is-open');
            });
        }
    });

    global.GFPL = {
        escapeHtml,
        getCookie,
        showToast,
        queueToastAfterReload,
        openModal,
        closeModal,
        clearErrorBox,
        clearFieldHighlights,
        showErrorBox,
        setButtonLoading,
    };
})(window);
