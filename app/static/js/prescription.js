/* Thao tác thêm, xóa, tìm thuốc và xác nhận hủy trên form kê thuốc. */
const prescriptionRows = document.querySelector("[data-prescription-rows]");
const rowTemplate = document.querySelector("[data-prescription-row-template]");

// Thêm một dòng trống, hoặc điền thuốc vừa chọn từ danh mục.
function addMedicationRow(medicationId = "") {
    const row = rowTemplate.content.firstElementChild.cloneNode(true);
    prescriptionRows.append(row);
    const select = row.querySelector('select[name="medication_id"]');
    select.value = medicationId;
    row.querySelector(medicationId ? 'input[name="dose"]' : "select").focus();
}

document.querySelector("[data-add-medication]").addEventListener("click", () => addMedicationRow());
prescriptionRows.addEventListener("click", (event) => {
    const removeButton = event.target.closest("[data-remove-medication]");
    if (removeButton) {
        removeButton.closest("[data-medication-row]").remove();
        document.querySelector("[data-add-medication]").focus();
    }
});

document.querySelectorAll("[data-pick-medication]").forEach((button) => {
    button.addEventListener("click", () => {
        const medicationId = button.dataset.pickMedication;
        const selects = Array.from(prescriptionRows.querySelectorAll("select"));
        const existing = selects.find((select) => select.value === medicationId);
        if (existing) {
            existing.focus();
            return;
        }
        const available = selects.find((select) => !select.value);
        if (available) {
            available.value = medicationId;
            available.closest("[data-medication-row]").querySelector('input[name="dose"]').focus();
        } else {
            addMedicationRow(medicationId);
        }
    });
});

// Chuẩn hóa dấu tiếng Việt để có thể tìm theo tên có dấu hoặc không dấu.
function searchKey(text) {
    return text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").trim();
}

const catalogRows = document.querySelectorAll("[data-medication-catalog-row]");
const noMedications = document.querySelector("[data-no-medications]");
document.querySelector("[data-medication-search]").addEventListener("input", (event) => {
    const keyword = searchKey(event.target.value);
    let visible = 0;
    catalogRows.forEach((row) => {
        row.hidden = !searchKey(row.dataset.search).includes(keyword);
        if (!row.hidden) visible += 1;
    });
    noMedications.hidden = visible > 0;
});

// Hủy chỉ quay lại phiếu điều trị sau khi bác sĩ xác nhận.
document.querySelector("[data-cancel-prescription]").addEventListener("click", (event) => {
    if (!window.confirm("Bạn có muốn hủy phiếu kê thuốc đang nhập không?")) {
        event.preventDefault();
    }
});
