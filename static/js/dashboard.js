(function () {
    'use strict';

    const G = window.GFPL;
    const STAGES = ['bom', 'clarification', 'production', 'testing', 'documentation', 'dispatch'];
    let isEditOrderMode = false;

    function updateStagePreviews() {
        const todayStr = new Date().toISOString().slice(0, 10);
        STAGES.forEach((key) => {
            const targetEl = document.getElementById(`id_${key}_target_date`);
            const actualEl = document.getElementById(`id_${key}_actual_date`);
            const previewEl = document.getElementById(`preview_${key}`);
            if (!previewEl || !targetEl || !actualEl) return;

            const t = targetEl.value;
            const a = actualEl.value;
            let text = 'Target Pending';
            let cls = 'badge-pending';

            if (a) {
                if (t && a > t) {
                    const days = Math.round((new Date(a) - new Date(t)) / 86400000);
                    text = `Delayed (${days}d)`;
                    cls = 'badge-danger';
                } else {
                    text = 'Completed';
                    cls = 'badge-success';
                }
            } else if (t) {
                if (todayStr > t) {
                    const days = Math.round((new Date(todayStr) - new Date(t)) / 86400000);
                    text = `Delayed (${days}d)`;
                    cls = 'badge-danger';
                } else {
                    text = 'In Progress';
                    cls = 'badge-info';
                }
            }
            previewEl.className = `badge ${cls}`;
            previewEl.textContent = text;
        });
    }

    STAGES.forEach((key) => {
        const t = document.getElementById(`id_${key}_target_date`);
        const a = document.getElementById(`id_${key}_actual_date`);
        if (t) t.addEventListener('change', updateStagePreviews);
        if (a) a.addEventListener('change', updateStagePreviews);
    });

    function validateOrderFormClient(form) {
        const errors = {};
        const soNo = (form.querySelector('[name="sales_order_no"]')?.value || '').trim();
        const cust = (form.querySelector('[name="customer_name"]')?.value || '').trim();
        const part = (form.querySelector('[name="part_no"]')?.value || '').trim();
        const desc = (form.querySelector('[name="description"]')?.value || '').trim();
        const qtyRaw = form.querySelector('[name="order_qty"]')?.value || '';
        const qty = Number(qtyRaw);
        const orderDate = form.querySelector('[name="order_date"]')?.value || '';
        const actualDisp = form.querySelector('[name="actual_dispatch_date"]')?.value || '';
        const stageDispActual = form.querySelector('[name="dispatch_actual_date"]')?.value || '';

        if (!soNo) errors.sales_order_no = ['Sales Order No. is required.'];
        else if (!/^[A-Za-z0-9][A-Za-z0-9\-/_. ]{0,49}$/.test(soNo)) {
            errors.sales_order_no = ['Sales Order No. must start with a letter or digit and use only letters, digits, spaces, -, /, _, or .'];
        }

        if (!cust || cust.length < 2) errors.customer_name = ['Customer Name must be at least 2 characters.'];
        if (!part) errors.part_no = ['Part No. is required.'];
        if (!desc) errors.description = ['Description is required.'];
        if (!qtyRaw || !Number.isInteger(qty) || qty < 1) {
            errors.order_qty = ['Order Qty must be a whole number of at least 1.'];
        }

        if (actualDisp && stageDispActual && actualDisp !== stageDispActual) {
            errors.dispatch_actual_date = ['Dispatch Stage Actual Date must match Actual Dispatch Date.'];
        }

        if (orderDate) {
            const afterFields = [
                'customer_req_dispatch_date',
                'actual_dispatch_date',
                'bom_actual_date',
                'clarification_actual_date',
                'production_actual_date',
                'testing_actual_date',
                'documentation_actual_date',
                'dispatch_actual_date',
            ];
            afterFields.forEach((fname) => {
                const val = form.querySelector(`[name="${fname}"]`)?.value || '';
                if (val && val < orderDate) {
                    errors[fname] = ['Date cannot be earlier than Order Date.'];
                }
            });
        }

        if (isEditOrderMode) {
            const pwd = form.querySelector('[name="action_password"]')?.value || '';
            if (!pwd) errors.action_password = ['Edit/Delete password is required to save changes.'];
        }

        return errors;
    }

    // Add New Sales Order button (No Password)
    const addOrderBtn = document.getElementById('btnOpenAddOrder');
    const orderForm = document.getElementById('salesOrderForm');
    const orderModalTitle = document.getElementById('orderModalTitle');
    const orderPasswordWrap = document.getElementById('orderPasswordWrap');
    const orderPasswordInput = document.getElementById('orderActionPassword');
    const btnSaveOrder = document.getElementById('btnSaveOrder');

    if (addOrderBtn && orderForm) {
        addOrderBtn.addEventListener('click', () => {
            isEditOrderMode = false;
            orderForm.reset();
            G.clearFieldHighlights(orderForm);
            G.clearErrorBox('orderModalErrors');
            orderForm.action = addOrderBtn.getAttribute('data-create-url');
            orderModalTitle.textContent = 'Add New Sales Order (No Password Required)';
            orderPasswordWrap.style.display = 'none';
            orderPasswordInput.required = false;
            orderPasswordInput.value = '';
            updateStagePreviews();
            G.openModal('orderModal');
        });
    }

    // Edit Sales Order buttons
    document.querySelectorAll('.btn-edit-order').forEach((btn) => {
        btn.addEventListener('click', async () => {
            const detailUrl = btn.getAttribute('data-detail-url');
            const editUrl = btn.getAttribute('data-edit-url');
            G.clearErrorBox('orderModalErrors');
            G.clearFieldHighlights(orderForm);
            G.setButtonLoading(btn, true, 'Loading...');

            try {
                const res = await fetch(detailUrl, {
                    headers: { 'X-Requested-With': 'XMLHttpRequest' },
                });
                const data = await res.json();
                if (!res.ok || !data.ok) {
                    G.showToast('Unable to load Sales Order details.', 'error');
                    return;
                }
                const o = data.order;
                isEditOrderMode = true;
                orderForm.action = editUrl;
                orderModalTitle.textContent = `Edit Sales Order #${o.sales_order_no}`;
                orderPasswordWrap.style.display = 'block';
                orderPasswordInput.required = true;
                orderPasswordInput.value = '';

                const mapFields = {
                    sales_order_no: o.sales_order_no,
                    customer_name: o.customer_name,
                    customer_po_ref: o.customer_po_ref,
                    part_no: o.part_no,
                    description: o.description,
                    order_qty: o.order_qty,
                    order_date: o.order_date,
                    customer_req_dispatch_date: o.customer_req_dispatch_date,
                    actual_dispatch_date: o.actual_dispatch_date,
                    remarks: o.remarks,
                };
                Object.entries(mapFields).forEach(([k, v]) => {
                    const el = document.getElementById(`id_${k}`);
                    if (el) el.value = v || '';
                });

                STAGES.forEach((key) => {
                    const st = (o.stages && o.stages[key]) || {};
                    const tEl = document.getElementById(`id_${key}_target_date`);
                    const aEl = document.getElementById(`id_${key}_actual_date`);
                    if (tEl) tEl.value = st.target_date || '';
                    if (aEl) aEl.value = st.actual_date || '';
                });

                updateStagePreviews();
                G.openModal('orderModal');
            } catch (_err) {
                G.showToast('Network error while loading Sales Order details.', 'error');
            } finally {
                G.setButtonLoading(btn, false);
            }
        });
    });

    // Submit Add / Edit Order
    if (orderForm) {
        orderForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('orderModalErrors');
            G.clearFieldHighlights(orderForm);

            const clientErrors = validateOrderFormClient(orderForm);
            if (Object.keys(clientErrors).length > 0) {
                G.showErrorBox('orderModalErrors', clientErrors, orderForm);
                G.showToast('Please fix the highlighted form validation errors.', 'error');
                return;
            }

            G.setButtonLoading(btnSaveOrder, true, 'Saving...');
            try {
                const res = await fetch(orderForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(orderForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'Sales Order saved.', 'success');
                    window.location.reload();
                } else {
                    const errs = data.errors || data.message || 'Validation failed.';
                    G.showErrorBox('orderModalErrors', errs, orderForm);
                    G.showToast('Unable to save Sales Order. Check modal errors.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('orderModalErrors', 'Network error while saving Sales Order.');
                G.showToast('Network error while saving Sales Order.', 'error');
            } finally {
                G.setButtonLoading(btnSaveOrder, false);
            }
        });
    }

    // RM Quick-Manage Modal
    const rmTableBody = document.getElementById('rmQuickTableBody');
    const rmQuickTitle = document.getElementById('rmQuickModalTitle');
    const rmQuickAddForm = document.getElementById('rmQuickAddForm');
    const btnQuickAddRm = document.getElementById('btnQuickAddRm');
    let activeRmListUrl = '';
    let activeRmTriggerBtn = null;

    async function loadRmModalItems(listUrl) {
        if (!rmTableBody) return;
        rmTableBody.innerHTML = '<tr><td colspan="7" class="empty-state">Loading RM items...</td></tr>';
        try {
            const res = await fetch(listUrl, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
            });
            const data = await res.json();
            if (!res.ok || !data.ok) {
                rmTableBody.innerHTML = '<tr><td colspan="7" class="empty-state">Unable to load RM items.</td></tr>';
                return;
            }
            if (!data.items.length) {
                rmTableBody.innerHTML = '<tr><td colspan="7" class="empty-state">No RM / Consumable items entered for this order yet.</td></tr>';
                if (activeRmTriggerBtn) activeRmTriggerBtn.textContent = 'RM (0)';
                return;
            }
            if (activeRmTriggerBtn) activeRmTriggerBtn.textContent = `RM (${data.items.length})`;
            rmTableBody.innerHTML = data.items.map((item) => `
                <tr>
                    <td><strong>${G.escapeHtml(item.item_name)}</strong>${item.specification ? `<div class="stage-dates">${G.escapeHtml(item.specification)}</div>` : ''}</td>
                    <td class="tabular-nums">${G.escapeHtml(item.quantity)} ${G.escapeHtml(item.unit)}</td>
                    <td>${G.escapeHtml(item.supplier_name || '-')}</td>
                    <td class="tabular-nums">${G.escapeHtml(item.required_date || '-')}</td>
                    <td class="tabular-nums">${G.escapeHtml(item.received_date || '-')}</td>
                    <td>
                        <span class="badge ${G.escapeHtml(item.badge_class)}">${G.escapeHtml(item.status)}</span>
                        ${item.delay_days > 0 ? `<div class="delay-chip">+${item.delay_days}d</div>` : ''}
                    </td>
                    <td>
                        <a href="/orders/${activeRmTriggerBtn ? activeRmTriggerBtn.getAttribute('data-order-id') : ''}/" class="btn btn-outline btn-sm">Manage</a>
                    </td>
                </tr>
            `).join('');
        } catch (_err) {
            rmTableBody.innerHTML = '<tr><td colspan="7" class="empty-state">Network error loading RM items.</td></tr>';
        }
    }

    document.querySelectorAll('.btn-open-rm-modal').forEach((btn) => {
        btn.addEventListener('click', () => {
            activeRmTriggerBtn = btn;
            activeRmListUrl = btn.getAttribute('data-rm-list-url');
            const addUrl = btn.getAttribute('data-rm-add-url');
            const soNo = btn.getAttribute('data-so-no');
            const customer = btn.getAttribute('data-customer');
            if (rmQuickTitle) rmQuickTitle.textContent = `RM / Consumable Monitoring — SO #${soNo} (${customer})`;
            if (rmQuickAddForm) {
                rmQuickAddForm.reset();
                rmQuickAddForm.action = addUrl;
                G.clearFieldHighlights(rmQuickAddForm);
            }
            G.clearErrorBox('rmModalErrors');
            G.openModal('rmQuickModal');
            loadRmModalItems(activeRmListUrl);
        });
    });

    if (rmQuickAddForm) {
        rmQuickAddForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('rmModalErrors');
            G.clearFieldHighlights(rmQuickAddForm);

            const itemName = (rmQuickAddForm.querySelector('[name="item_name"]')?.value || '').trim();
            const qtyVal = Number(rmQuickAddForm.querySelector('[name="quantity"]')?.value || '');
            const unitVal = (rmQuickAddForm.querySelector('[name="unit"]')?.value || '').trim();
            const clientErrors = {};
            if (itemName.length < 2) clientErrors.item_name = ['Item name must be at least 2 characters.'];
            if (!qtyVal || qtyVal <= 0) clientErrors.quantity = ['Quantity must be greater than zero.'];
            if (!unitVal) clientErrors.unit = ['Unit is required.'];

            if (Object.keys(clientErrors).length > 0) {
                G.showErrorBox('rmModalErrors', clientErrors, rmQuickAddForm);
                return;
            }

            G.setButtonLoading(btnQuickAddRm, true, 'Adding...');
            try {
                const res = await fetch(rmQuickAddForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(rmQuickAddForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.showToast(data.message || 'RM item added.', 'success');
                    rmQuickAddForm.reset();
                    loadRmModalItems(activeRmListUrl);
                } else {
                    G.showErrorBox('rmModalErrors', data.errors || 'Failed to add RM item.', rmQuickAddForm);
                }
            } catch (_err) {
                G.showErrorBox('rmModalErrors', 'Network error while adding RM item.');
            } finally {
                G.setButtonLoading(btnQuickAddRm, false);
            }
        });
    }

    // Delete Order modal
    const deleteForm = document.getElementById('deleteOrderForm');
    const deleteConfirmText = document.getElementById('deleteConfirmText');
    const btnConfirmDeleteOrder = document.getElementById('btnConfirmDeleteOrder');

    document.querySelectorAll('.btn-delete-order').forEach((btn) => {
        btn.addEventListener('click', () => {
            G.clearErrorBox('deleteModalErrors');
            G.clearFieldHighlights(deleteForm);
            deleteForm.reset();
            deleteForm.action = btn.getAttribute('data-delete-url');
            const soNo = btn.getAttribute('data-so-no');
            const cust = btn.getAttribute('data-customer');
            deleteConfirmText.textContent = `Delete Sales Order ${soNo} (${cust})? This will also remove any linked RM/Consumable records.`;
            G.openModal('deleteOrderModal');
        });
    });

    if (deleteForm) {
        deleteForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('deleteModalErrors');
            G.clearFieldHighlights(deleteForm);

            const pwd = deleteForm.querySelector('[name="action_password"]')?.value || '';
            if (!pwd) {
                G.showErrorBox('deleteModalErrors', { action_password: ['Edit/Delete password is required.'] }, deleteForm);
                return;
            }

            G.setButtonLoading(btnConfirmDeleteOrder, true, 'Deleting...');
            try {
                const res = await fetch(deleteForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(deleteForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'Sales Order deleted.', 'success');
                    window.location.reload();
                } else {
                    G.showErrorBox('deleteModalErrors', data.errors || 'Failed to delete order.', deleteForm);
                    G.showToast('Delete failed. Check password.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('deleteModalErrors', 'Network error while deleting Sales Order.');
            } finally {
                G.setButtonLoading(btnConfirmDeleteOrder, false);
            }
        });
    }

    // Clear All Data modal
    const btnClearAll = document.getElementById('btnOpenClearAll');
    const clearAllForm = document.getElementById('clearAllForm');
    const btnConfirmClearAll = document.getElementById('btnConfirmClearAll');

    if (btnClearAll && clearAllForm) {
        btnClearAll.addEventListener('click', () => {
            clearAllForm.reset();
            G.clearFieldHighlights(clearAllForm);
            G.clearErrorBox('clearAllErrors');
            G.openModal('clearAllModal');
        });

        clearAllForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('clearAllErrors');
            G.clearFieldHighlights(clearAllForm);

            const confirmCheck = document.getElementById('clearAllConfirmCheck');
            const pwd = clearAllForm.querySelector('[name="action_password"]')?.value || '';
            const errs = {};
            if (confirmCheck && !confirmCheck.checked) {
                errs.__all__ = ['Please check the confirmation box to proceed.'];
            }
            if (!pwd) {
                errs.action_password = ['Edit/Delete password is required.'];
            }
            if (Object.keys(errs).length > 0) {
                G.showErrorBox('clearAllErrors', errs, clearAllForm);
                return;
            }

            G.setButtonLoading(btnConfirmClearAll, true, 'Clearing...');
            try {
                const res = await fetch(clearAllForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(clearAllForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'All data cleared.', 'warning', 'Data Cleared');
                    window.location.reload();
                } else {
                    G.showErrorBox('clearAllErrors', data.errors || 'Incorrect password.', clearAllForm);
                    G.showToast('Clear All failed. Verify password.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('clearAllErrors', 'Network error while clearing data.');
            } finally {
                G.setButtonLoading(btnConfirmClearAll, false);
            }
        });
    }

    // Change Password modal
    const btnChangePwd = document.getElementById('btnOpenChangePwd');
    const changePwdForm = document.getElementById('changePasswordForm');
    const btnSubmitChangePwd = document.getElementById('btnSubmitChangePwd');

    if (btnChangePwd && changePwdForm) {
        btnChangePwd.addEventListener('click', () => {
            changePwdForm.reset();
            G.clearFieldHighlights(changePwdForm);
            G.clearErrorBox('changePwdErrors');
            G.openModal('changePasswordModal');
        });

        changePwdForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('changePwdErrors');
            G.clearFieldHighlights(changePwdForm);

            const cur = changePwdForm.querySelector('[name="current_password"]')?.value || '';
            const nw = changePwdForm.querySelector('[name="new_password"]')?.value || '';
            const conf = changePwdForm.querySelector('[name="confirm_password"]')?.value || '';
            const errs = {};
            if (!cur) errs.current_password = ['Current password is required.'];
            if (nw.length < 6) errs.new_password = ['New password must be at least 6 characters.'];
            if (cur && nw && cur === nw) errs.new_password = ['New password must differ from current password.'];
            if (nw !== conf) errs.confirm_password = ['New password and confirmation do not match.'];

            if (Object.keys(errs).length > 0) {
                G.showErrorBox('changePwdErrors', errs, changePwdForm);
                return;
            }

            G.setButtonLoading(btnSubmitChangePwd, true, 'Updating...');
            try {
                const res = await fetch(changePwdForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(changePwdForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'Password updated.', 'success');
                    window.location.reload();
                } else {
                    G.showErrorBox('changePwdErrors', data.errors || 'Unable to update password.', changePwdForm);
                    G.showToast('Password update failed.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('changePwdErrors', 'Network error while updating password.');
            } finally {
                G.setButtonLoading(btnSubmitChangePwd, false);
            }
        });
    }

    // Upload Excel / CSV modal
    const btnUpload = document.getElementById('btnOpenUpload');
    const uploadForm = document.getElementById('uploadTrackerForm');
    const replacePwdWrap = document.getElementById('uploadReplacePasswordWrap');
    const replacePwdInput = document.getElementById('uploadActionPassword');
    const btnSubmitUpload = document.getElementById('btnSubmitUpload');

    if (btnUpload && uploadForm) {
        btnUpload.addEventListener('click', () => {
            uploadForm.reset();
            G.clearFieldHighlights(uploadForm);
            G.clearErrorBox('uploadModalErrors');
            if (replacePwdWrap) replacePwdWrap.style.display = 'none';
            if (replacePwdInput) replacePwdInput.required = false;
            G.openModal('uploadModal');
        });

        uploadForm.querySelectorAll('input[name="import_mode"]').forEach((radio) => {
            radio.addEventListener('change', () => {
                const isReplace = radio.value === 'replace' && radio.checked;
                replacePwdWrap.style.display = isReplace ? 'block' : 'none';
                replacePwdInput.required = isReplace;
            });
        });

        uploadForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            G.clearErrorBox('uploadModalErrors');
            G.clearFieldHighlights(uploadForm);

            const fileInput = document.getElementById('trackerFileInput');
            const file = fileInput && fileInput.files ? fileInput.files[0] : null;
            const mode = uploadForm.querySelector('input[name="import_mode"]:checked')?.value || 'append';
            const errs = {};

            if (!file) {
                errs.tracker_file = ['Please select an .xlsx or .csv file.'];
            } else {
                const lowerName = file.name.toLowerCase();
                if (!lowerName.endsWith('.xlsx') && !lowerName.endsWith('.csv')) {
                    errs.tracker_file = ['Only .xlsx and .csv files are supported.'];
                } else if (file.size > 10 * 1024 * 1024) {
                    errs.tracker_file = ['File size exceeds the 10 MB limit.'];
                }
            }

            if (mode === 'replace' && !replacePwdInput.value) {
                errs.action_password = ['Edit/Delete password is required to replace all existing orders.'];
            }

            if (Object.keys(errs).length > 0) {
                G.showErrorBox('uploadModalErrors', errs, uploadForm);
                return;
            }

            G.setButtonLoading(btnSubmitUpload, true, 'Importing...');
            try {
                const res = await fetch(uploadForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': G.getCookie('csrftoken'),
                    },
                    body: new FormData(uploadForm),
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    G.queueToastAfterReload(data.message || 'Tracker imported.', 'success', 'Import Complete');
                    window.location.reload();
                } else {
                    const combined = [];
                    if (data.message) combined.push(data.message);
                    if (Array.isArray(data.errors)) combined.push(...data.errors);
                    else if (data.errors) combined.push(data.errors);
                    G.showErrorBox('uploadModalErrors', combined.length ? combined : 'Upload failed.');
                    G.showToast('Import validation failed. Review errors.', 'error');
                }
            } catch (_err) {
                G.showErrorBox('uploadModalErrors', 'Network error during file upload.');
            } finally {
                G.setButtonLoading(btnSubmitUpload, false);
            }
        });
    }

    // Auto-submit filter dropdowns and per-page selector
    document.querySelectorAll('.auto-submit-filter').forEach((sel) => {
        sel.addEventListener('change', () => {
            const form = sel.closest('form');
            if (form) form.submit();
        });
    });

    const perPageSelect = document.getElementById('perPageSelect');
    if (perPageSelect) {
        perPageSelect.addEventListener('change', () => {
            const url = new URL(window.location.href);
            url.searchParams.set('per_page', perPageSelect.value);
            url.searchParams.set('page', '1');
            window.location.href = url.toString();
        });
    }
})();
