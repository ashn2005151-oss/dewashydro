(function () {
    'use strict';

    const G = window.GFPL;

    function validateRmForm(form, requirePassword = false) {
        const errs = {};
        const name = (form.querySelector('[name="item_name"]')?.value || '').trim();
        const qty = Number(form.querySelector('[name="quantity"]')?.value || '');
        const unit = (form.querySelector('[name="unit"]')?.value || '').trim();

        if (name.length < 2) errs.item_name = ['Item Name must be at least 2 characters.'];
        if (!qty || qty <= 0) errs.quantity = ['Quantity must be greater than zero.'];
        if (!unit) errs.unit = ['Unit is required.'];

        if (requirePassword) {
            const pwd = form.querySelector('[name="action_password"]')?.value || '';
            if (!pwd) errs.action_password = ['Edit/Delete password is required.'];
        }
        return errs;
    }

    // Add RM item on detail page
    const addRmForm = document.getElementById('detailAddRmForm');
    const btnDetailAddRm = document.getElementById('btnDetailAddRm');
    if (addRmForm) {
        addRmForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('addRmErrors');
            G.clearFieldHighlights(addRmForm);

            const errs = validateRmForm(addRmForm, false);
            if (Object.keys(errs).length > 0) {
                G.showErrorBox('addRmErrors', errs, addRmForm);
                G.showToast('Please correct RM item fields.', 'error');
                return;
            }

            G.setButtonLoading(btnDetailAddRm, true, 'Adding...');
            try {
                const res = await fetch(addRmForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(addRmForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'RM item added.', 'success');
                    window.location.reload();
                } else {
                    G.showErrorBox('addRmErrors', data.errors || 'Failed to add RM item.', addRmForm);
                    G.showToast('Unable to add RM item.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('addRmErrors', 'Network error while adding RM item.');
            } finally {
                G.setButtonLoading(btnDetailAddRm, false);
            }
        });
    }

    // Edit RM item modal
    const editRmForm = document.getElementById('editRmForm');
    const btnConfirmEditRm = document.getElementById('btnConfirmEditRm');
    document.querySelectorAll('.btn-edit-rm').forEach((btn) => {
        btn.addEventListener('click', () => {
            G.clearErrorBox('editRmErrors');
            G.clearFieldHighlights(editRmForm);
            editRmForm.reset();
            editRmForm.action = btn.getAttribute('data-update-url');
            document.getElementById('edit_rm_item_name').value = btn.getAttribute('data-item-name') || '';
            document.getElementById('edit_rm_specification').value = btn.getAttribute('data-spec') || '';
            document.getElementById('edit_rm_quantity').value = btn.getAttribute('data-qty') || '1';
            document.getElementById('edit_rm_unit').value = btn.getAttribute('data-unit') || 'Nos';
            document.getElementById('edit_rm_supplier').value = btn.getAttribute('data-supplier') || '';
            document.getElementById('edit_rm_required').value = btn.getAttribute('data-required') || '';
            document.getElementById('edit_rm_received').value = btn.getAttribute('data-received') || '';
            document.getElementById('edit_rm_remarks').value = btn.getAttribute('data-remarks') || '';
            G.openModal('editRmModal');
        });
    });

    if (editRmForm) {
        editRmForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('editRmErrors');
            G.clearFieldHighlights(editRmForm);

            const errs = validateRmForm(editRmForm, true);
            if (Object.keys(errs).length > 0) {
                G.showErrorBox('editRmErrors', errs, editRmForm);
                return;
            }

            G.setButtonLoading(btnConfirmEditRm, true, 'Saving...');
            try {
                const res = await fetch(editRmForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(editRmForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'RM item updated.', 'success');
                    window.location.reload();
                } else {
                    G.showErrorBox('editRmErrors', data.errors || 'Failed to update RM item.', editRmForm);
                    G.showToast('Update failed. Check password or inputs.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('editRmErrors', 'Network error while updating RM item.');
            } finally {
                G.setButtonLoading(btnConfirmEditRm, false);
            }
        });
    }

    // Delete RM item modal
    const deleteRmForm = document.getElementById('deleteRmForm');
    const deleteRmText = document.getElementById('deleteRmConfirmText');
    const btnConfirmDeleteRm = document.getElementById('btnConfirmDeleteRm');

    document.querySelectorAll('.btn-delete-rm').forEach((btn) => {
        btn.addEventListener('click', () => {
            G.clearErrorBox('deleteRmErrors');
            G.clearFieldHighlights(deleteRmForm);
            deleteRmForm.reset();
            deleteRmForm.action = btn.getAttribute('data-delete-url');
            deleteRmText.textContent = `Delete RM item "${btn.getAttribute('data-item-name')}"?`;
            G.openModal('deleteRmModal');
        });
    });

    if (deleteRmForm) {
        deleteRmForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('deleteRmErrors');
            G.clearFieldHighlights(deleteRmForm);

            const pwd = deleteRmForm.querySelector('[name="action_password"]')?.value || '';
            if (!pwd) {
                G.showErrorBox('deleteRmErrors', { action_password: ['Edit/Delete password is required.'] }, deleteRmForm);
                return;
            }

            G.setButtonLoading(btnConfirmDeleteRm, true, 'Deleting...');
            try {
                const res = await fetch(deleteRmForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(deleteRmForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'RM item deleted.', 'success');
                    window.location.reload();
                } else {
                    G.showErrorBox('deleteRmErrors', data.errors || 'Failed to delete RM item.', deleteRmForm);
                    G.showToast('Delete failed. Check password.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('deleteRmErrors', 'Network error while deleting RM item.');
            } finally {
                G.setButtonLoading(btnConfirmDeleteRm, false);
            }
        });
    }
})();
