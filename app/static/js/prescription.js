/* Thao tác thêm, xóa, tìm thuốc và xác nhận hủy trên form kê thuốc. */
const prescriptionRows = document.querySelector("[data-prescription-rows]");
const rowTemplate = document.querySelector("[data-prescription-row-template]");

// Giữ thông báo ngay dưới ô sai để bác sĩ vẫn thấy lỗi sau khi bấm Lưu.
let errorField = null;
function clearFieldError() {
    if (!errorField) return;
    errorField.classList.remove("is-invalid");
    errorField.removeAttribute("aria-invalid");
    errorField.removeAttribute("aria-describedby");
    document.getElementById("medication-error").remove();
    errorField = null;
}

function showFieldError(field, message) {
    clearFieldError();
    const error = document.createElement("small");
    error.id = "medication-error";
    error.className = "text-danger";
    error.setAttribute("role", "alert");
    error.textContent = message;
    field.after(error);
    field.classList.add("is-invalid");
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", error.id);
    field.focus();
    errorField = field;
    return false;
}

// Đổi thuốc ở một trong hai dòng đều có thể giải quyết lỗi trùng.
prescriptionRows.addEventListener("change", (event) => {
    if (event.target.name === "medication_id" && errorField?.name === "medication_id") {
        clearFieldError();
    }
});
prescriptionRows.addEventListener("input", (event) => {
    if (event.target === errorField) clearFieldError();
});

// Kiểm tra cả các dòng đã sửa trước khi thêm dòng mới hoặc lưu đơn.
function validateMedicationRows() {
    clearFieldError();
    const seen = new Set();
    for (const row of prescriptionRows.querySelectorAll("[data-medication-row]")) {
        const fields = row.elements;
        const medication = fields.medication_id;
        if (!medication.value || medication.selectedOptions[0].disabled) {
            return showFieldError(medication, "Vui lòng chọn thuốc được phép kê.");
        }
        if (seen.has(medication.value)) {
            return showFieldError(medication, "Thuốc này đã có trong đơn. Hãy chọn thuốc khác hoặc xóa dòng này.");
        }
        seen.add(medication.value);

        for (const field of [fields.dose, fields.dose_unit, fields.days, fields.quantity]) {
            if (field.name === "dose_unit") {
                field.value = normalizeDoseUnit(field.value);
                // Kiểm tra cả mẫu chữ cái và giới hạn độ dài khai báo trên ô nhập.
                if (!field.validity.valid || field.value.length > field.maxLength) {
                    return showFieldError(field, "Đơn vị phải có chữ cái và tối đa 30 ký tự, ví dụ viên/ngày.");
                }
            } else if (!/^[0-9]+$/.test(field.value) || !field.validity.valid) {
                return showFieldError(field, "Vui lòng nhập số nguyên dương trong giới hạn cho phép.");
            }
        }
    }
    return true;
}

// Dòng có ít nhất một ô đã nhập được xem là bác sĩ đang kê thuốc.
function hasEnteredMedication() {
    return Array.from(prescriptionRows.querySelectorAll("[data-medication-row]")).some((row) =>
        Array.from(row.elements).some((field) => field.name && field.value.trim())
    );
}

// Kiểm tra theo thứ tự từng dòng, kể cả khi dòng trùng còn thiếu liều dùng.
const prescriptionForm = prescriptionRows.closest("form");
prescriptionForm.noValidate = true;
prescriptionForm.addEventListener("submit", (event) => {
    if (!hasEnteredMedication()) {
        event.preventDefault();
        const firstMedication = prescriptionRows.querySelector('select[name="medication_id"]');
        if (firstMedication) {
            showFieldError(firstMedication, "Đơn chưa có thuốc. Nếu không cần kê thuốc, chọn Không kê thuốc.");
        } else {
            window.alert("Đơn chưa có thuốc. Nếu không cần kê thuốc, chọn Không kê thuốc.");
        }
        return;
    }
    if (!validateMedicationRows()) event.preventDefault();
});

// Bỏ khoảng trắng quanh dấu "/" khi bác sĩ nhập tay, kể cả ở dòng mới.
function normalizeDoseUnit(value) {
    return value.split("/").map(part => part.trim()).join("/");
}

prescriptionRows.addEventListener("change", (event) => {
    if (event.target.name === "dose_unit") {
        event.target.value = normalizeDoseUnit(event.target.value);
    }
});

// Thêm một dòng trống, hoặc điền thuốc vừa chọn từ danh mục.
function addMedicationRow(medicationId = "") {
    if (!validateMedicationRows()) return;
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
        clearFieldError();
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
            showFieldError(existing, "Thuốc này đã có trong đơn.");
            return;
        }
        const available = selects.find((select) => !select.value);
        if (available) {
            clearFieldError();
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

// Không kê thuốc chỉ hỏi lại khi bác sĩ đã nhập thuốc, tránh mất dữ liệu đang nhập.
document.querySelector("[data-skip-prescription]").addEventListener("click", (event) => {
    if (hasEnteredMedication()
        && !window.confirm("Bạn đã nhập thuốc. Bỏ các thuốc đang nhập và không kê thuốc cho lần khám này?")) {
        event.preventDefault();
    }
});
