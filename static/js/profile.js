(function () {
    'use strict';

    const G = window.GFPL;

    const profileForm = document.getElementById('profileUpdateForm');
    const btnSaveProfile = document.getElementById('btnSaveProfile');
    if (profileForm) {
        profileForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('profileErrors');
            G.clearFieldHighlights(profileForm);

            const firstName = (profileForm.querySelector('[name="first_name"]')?.value || '').trim();
            const email = (profileForm.querySelector('[name="email"]')?.value || '').trim();
            const errs = {};
            if (firstName.length < 2) errs.first_name = ['First name must be at least 2 characters.'];
            if (!email || !email.includes('@')) errs.email = ['Please enter a valid email address.'];

            if (Object.keys(errs).length > 0) {
                G.showErrorBox('profileErrors', errs, profileForm);
                G.showToast('Please fix profile validation errors.', 'error');
                return;
            }

            G.setButtonLoading(btnSaveProfile, true, 'Saving...');
            try {
                const res = await fetch(profileForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(profileForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'Profile updated.', 'success');
                    window.location.reload();
                } else {
                    G.showErrorBox('profileErrors', data.errors || 'Failed to update profile.', profileForm);
                    G.showToast('Profile update failed.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('profileErrors', 'Network error while updating profile.');
            } finally {
                G.setButtonLoading(btnSaveProfile, false);
            }
        });
    }

    const pwdForm = document.getElementById('accountPwdForm');
    const btnPwd = document.getElementById('btnChangeAccountPwd');
    if (pwdForm) {
        pwdForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('accountPwdErrors');
            G.clearFieldHighlights(pwdForm);

            const cur = pwdForm.querySelector('[name="current_password"]')?.value || '';
            const nw = pwdForm.querySelector('[name="new_password"]')?.value || '';
            const conf = pwdForm.querySelector('[name="confirm_password"]')?.value || '';
            const errs = {};
            if (!cur) errs.current_password = ['Current password is required.'];
            if (nw.length < 6) errs.new_password = ['New password must be at least 6 characters.'];
            if (cur && nw && cur === nw) errs.new_password = ['New password must differ from current password.'];
            if (nw !== conf) errs.confirm_password = ['Passwords do not match.'];

            if (Object.keys(errs).length > 0) {
                G.showErrorBox('accountPwdErrors', errs, pwdForm);
                G.showToast('Check password validation rules.', 'error');
                return;
            }

            G.setButtonLoading(btnPwd, true, 'Updating...');
            try {
                const res = await fetch(pwdForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(pwdForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    pwdForm.reset();
                    G.showToast(data.message || 'Account password changed.', 'success');
                } else {
                    G.showErrorBox('accountPwdErrors', data.errors || 'Failed to change password.', pwdForm);
                    G.showToast('Password update failed.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('accountPwdErrors', 'Network error while changing password.');
            } finally {
                G.setButtonLoading(btnPwd, false);
            }
        });
    }
})();
