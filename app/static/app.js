document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const itemsTbody = document.getElementById("itemsTbody");
    const btnAddRow = document.getElementById("btnAddRow");
    const btnClearRows = document.getElementById("btnClearRows");
    const btnCalculate = document.getElementById("btnCalculate");
    const btnCalculateTop = document.getElementById("btnCalculateTop");

    const excelDropzone = document.getElementById("excelDropzone");
    const excelFileInput = document.getElementById("excelFileInput");
    const ocrDropzone = document.getElementById("ocrDropzone");
    const ocrFileInput = document.getElementById("ocrFileInput");

    // Config Inputs
    const rollWidthsCheckboxes = document.getElementById("rollWidthsCheckboxes");
    const cutToleranceInput = document.getElementById("cutTolerance");
    const splicingOverlapInput = document.getElementById("splicingOverlap");
    const chkCombineRolls = document.getElementById("chkCombineRolls");

    // Result Containers
    const emptyState = document.getElementById("emptyState");
    const kpiGrid = document.getElementById("kpiGrid");
    const comparisonCard = document.getElementById("comparisonCard");
    const comparisonTbody = document.getElementById("comparisonTbody");
    const combinedCard = document.getElementById("combinedCard");
    const previewCard = document.getElementById("previewCard");

    // KPI Values
    const kpiSurfaceNet = document.getElementById("kpiSurfaceNet");
    const kpiFilmTotal = document.getElementById("kpiFilmTotal");
    const kpiBestRollName = document.getElementById("kpiBestRollName");
    const kpiLinearMeters = document.getElementById("kpiLinearMeters");
    const kpiWastePct = document.getElementById("kpiWastePct");
    const kpiWasteM2 = document.getElementById("kpiWasteM2");

    // Export Modal
    const btnExportSummary = document.getElementById("btnExportSummary");
    const exportModal = document.getElementById("exportModal");
    const btnCloseModal = document.getElementById("btnCloseModal");
    const btnCopyExport = document.getElementById("btnCopyExport");
    const exportTextarea = document.getElementById("exportTextarea");

    let currentQuoteResult = null;
    let rowIdCounter = 1;

    // Default Demo Data
    const defaultDemoItems = [
        { label: "Ventana Principal (Fachada)", width: 140, height: 210, qty: 2, orientation: "auto" },
        { label: "Ventana Lateral", width: 90, height: 160, qty: 4, orientation: "auto" },
        { label: "Ventanal Doble (Empalme)", width: 220, height: 180, qty: 1, orientation: "auto" }
    ];

    function createRowHTML(item = {}) {
        const id = rowIdCounter++;
        const label = item.label || `Ventana ${id}`;
        const width = item.width || "";
        const height = item.height || "";
        const qty = item.qty || 1;
        const orientation = item.orientation || "auto";

        const tr = document.createElement("tr");
        tr.dataset.rowId = id;
        tr.innerHTML = `
            <td>
                <input type="text" class="row-label" value="${label}" placeholder="Descripción vidrio">
            </td>
            <td>
                <input type="number" class="row-width" value="${width}" placeholder="120" min="1" step="0.1">
            </td>
            <td>
                <input type="number" class="row-height" value="${height}" placeholder="150" min="1" step="0.1">
            </td>
            <td>
                <input type="number" class="row-qty" value="${qty}" min="1" step="1" style="text-align: center;">
            </td>
            <td>
                <select class="row-orientation">
                    <option value="auto" ${orientation === 'auto' ? 'selected' : ''}>🔄 Automática (Menor merma)</option>
                    <option value="fixed_horizontal" ${orientation === 'fixed_horizontal' ? 'selected' : ''}>↔️ Fija Horizontal (Ancho a Rollo)</option>
                    <option value="fixed_vertical" ${orientation === 'fixed_vertical' ? 'selected' : ''}>↕️ Fija Vertical (Alto a Rollo)</option>
                </select>
            </td>
            <td style="text-align: center;">
                <button class="btn btn-ghost danger-ghost btn-sm btn-delete-row" title="Eliminar">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </td>
        `;

        tr.querySelector(".btn-delete-row").addEventListener("click", () => {
            tr.remove();
            if (itemsTbody.children.length === 0) {
                addNewRow();
            }
        });

        return tr;
    }

    function addNewRow(item = {}) {
        itemsTbody.appendChild(createRowHTML(item));
    }

    // Load initial demo rows
    defaultDemoItems.forEach(item => addNewRow(item));

    btnAddRow.addEventListener("click", () => addNewRow());
    btnClearRows.addEventListener("click", () => {
        itemsTbody.innerHTML = "";
        addNewRow();
    });

    // File Upload Handlers
    excelDropzone.addEventListener("click", () => excelFileInput.click());
    ocrDropzone.addEventListener("click", () => ocrFileInput.click());

    excelFileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            uploadFile("/api/upload/excel", e.target.files[0]);
        }
    });

    ocrFileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            uploadFile("/api/upload/ocr", e.target.files[0]);
        }
    });

    // Drag and drop handlers
    [excelDropzone, ocrDropzone].forEach(dropzone => {
        dropzone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropzone.classList.add("drag-over");
        });
        dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag-over"));
    });

    excelDropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        excelDropzone.classList.remove("drag-over");
        if (e.dataTransfer.files.length > 0) {
            uploadFile("/api/upload/excel", e.dataTransfer.files[0]);
        }
    });

    ocrDropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        ocrDropzone.classList.remove("drag-over");
        if (e.dataTransfer.files.length > 0) {
            uploadFile("/api/upload/ocr", e.dataTransfer.files[0]);
        }
    });

    async function uploadFile(endpoint, file) {
        const formData = new FormData();
        formData.append("file", file);

        try {
            const resp = await fetch(endpoint, {
                method: "POST",
                body: formData
            });

            if (!resp.ok) {
                const err = await resp.json();
                alert(err.detail || "Error al procesar archivo");
                return;
            }

            const items = await resp.json();
            if (items && items.length > 0) {
                itemsTbody.innerHTML = "";
                items.forEach(it => {
                    addNewRow({
                        label: it.label,
                        width: it.width_cm,
                        height: it.height_cm,
                        qty: it.quantity,
                        orientation: it.orientation
                    });
                });
                performCalculation();
            } else {
                alert("No se encontraron registros de vidrios válidos.");
            }
        } catch (e) {
            alert("Error de conexión al cargar el archivo.");
        }
    }

    // Calculation Handler
    btnCalculate.addEventListener("click", performCalculation);
    btnCalculateTop.addEventListener("click", performCalculation);

    async function performCalculation() {
        const rows = itemsTbody.querySelectorAll("tr");
        const glassItems = [];

        rows.forEach((row, idx) => {
            const label = row.querySelector(".row-label").value.trim() || `Ventana ${idx + 1}`;
            const width = parseFloat(row.querySelector(".row-width").value);
            const height = parseFloat(row.querySelector(".row-height").value);
            const qty = parseInt(row.querySelector(".row-qty").value) || 1;
            const orientation = row.querySelector(".row-orientation").value;

            if (width > 0 && height > 0) {
                glassItems.push({
                    id: String(idx + 1),
                    label: label,
                    width_cm: width,
                    height_cm: height,
                    quantity: qty,
                    orientation: orientation,
                    allow_splicing: true
                });
            }
        });

        if (glassItems.length === 0) {
            alert("Por favor ingresa al menos un vidrio con dimensiones válidas.");
            return;
        }

        // Selected Roll Widths
        const selectedRolls = [];
        rollWidthsCheckboxes.querySelectorAll("input[type='checkbox']:checked").forEach(cb => {
            selectedRolls.push(parseFloat(cb.value));
        });

        if (selectedRolls.length === 0) {
            alert("Por favor selecciona al menos un ancho de rollo a comparar.");
            return;
        }

        const payload = {
            items: glassItems,
            settings: {
                roll_widths_m: selectedRolls,
                cut_tolerance_cm: parseFloat(cutToleranceInput.value) || 0,
                overlap_cm: parseFloat(splicingOverlapInput.value) || 0,
                combine_rolls: chkCombineRolls.checked
            }
        };

        try {
            const resp = await fetch("/api/quote", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });

            if (!resp.ok) {
                const err = await resp.json();
                alert(err.detail || "Error en el cálculo.");
                return;
            }

            currentQuoteResult = await resp.json();
            renderResults(currentQuoteResult);
        } catch (e) {
            alert("Error al conectar con el servidor de cálculo.");
        }
    }

    function renderResults(result) {
        emptyState.classList.add("hidden");
        kpiGrid.classList.remove("hidden");
        comparisonCard.classList.remove("hidden");

        // Surface area
        kpiSurfaceNet.innerHTML = `${result.total_net_surface_m2.toFixed(2)} <small>m²</small>`;

        // Best individual roll option
        let bestRoll = result.comparisons[0];
        result.comparisons.forEach(c => {
            if (c.total_film_m2 < bestRoll.total_film_m2) {
                bestRoll = c;
            }
        });

        kpiFilmTotal.innerHTML = `${bestRoll.total_film_m2.toFixed(2)} <small>m²</small>`;
        kpiBestRollName.textContent = `Rollo Recomendado: ${bestRoll.roll_width_m} m`;
        kpiLinearMeters.innerHTML = `${bestRoll.linear_meters.toFixed(2)} <small>m</small>`;
        kpiWastePct.innerHTML = `${bestRoll.waste_percentage.toFixed(1)} <small>%</small>`;
        kpiWasteM2.textContent = `${bestRoll.waste_m2.toFixed(2)} m² desperdicio`;

        // Render Comparison Table
        comparisonTbody.innerHTML = "";
        result.comparisons.forEach(comp => {
            const tr = document.createElement("tr");
            const isBest = comp.roll_width_m === bestRoll.roll_width_m;
            tr.innerHTML = `
                <td><strong>Rollo ${comp.roll_width_m} m (${(comp.roll_width_m * 39.3701).toFixed(0)}")</strong></td>
                <td><strong style="color: var(--accent-amber);">${comp.linear_meters.toFixed(2)} metros</strong></td>
                <td>${comp.total_film_m2.toFixed(2)} m²</td>
                <td>${result.total_net_surface_m2.toFixed(2)} m²</td>
                <td>${comp.waste_m2.toFixed(2)} m² (${comp.waste_percentage.toFixed(1)}%)</td>
                <td>
                    ${isBest ? '<span class="badge badge-success"><i class="fa-solid fa-star"></i> Menor Desperdicio</span>' : '<span class="badge badge-info">Opción Viable</span>'}
                </td>
            `;
            comparisonTbody.appendChild(tr);
        });

        // Render Combined Option if present
        if (result.combined_option) {
            combinedCard.classList.remove("hidden");
            const comb = result.combined_option;
            document.getElementById("combinedTotalMeters").textContent = `${comb.total_linear_meters.toFixed(2)} m`;
            document.getElementById("combinedTotalFilm").textContent = `${comb.total_film_m2.toFixed(2)} m²`;
            document.getElementById("combinedWastePct").textContent = `${comb.waste_percentage.toFixed(1)}%`;

            const breakdownContainer = document.getElementById("combinedRollBreakdown");
            breakdownContainer.innerHTML = "";
            for (const [w, meters] of Object.entries(comb.breakdown_by_roll)) {
                if (meters > 0) {
                    const pill = document.createElement("div");
                    pill.className = "roll-pill";
                    pill.innerHTML = `Rollo <strong>${w}m</strong>: ${meters.toFixed(2)} m.l.`;
                    breakdownContainer.appendChild(pill);
                }
            }

            const assignmentsTbody = document.getElementById("combinedAssignmentsTbody");
            assignmentsTbody.innerHTML = "";
            comb.assignments.forEach(asgn => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td>${asgn.glass_label}</td>
                    <td><span class="badge badge-info">Rollo ${asgn.assigned_roll_width_m} m</span></td>
                    <td>${asgn.linear_meters.toFixed(2)} m</td>
                    <td>${asgn.film_m2.toFixed(2)} m²</td>
                `;
                assignmentsTbody.appendChild(tr);
            });
        } else {
            combinedCard.classList.add("hidden");
        }

        // Render Visual Preview
        renderVisualPreview(bestRoll);
    }

    function renderVisualPreview(rollResult) {
        previewCard.classList.remove("hidden");
        const previewSelect = document.getElementById("previewRollSelect");
        const rollCanvas = document.getElementById("rollCanvas");

        previewSelect.innerHTML = "";
        currentQuoteResult.comparisons.forEach(c => {
            const opt = document.createElement("option");
            opt.value = c.roll_width_m;
            opt.textContent = `Rollo ${c.roll_width_m} m (${c.linear_meters} m.l.)`;
            if (c.roll_width_m === rollResult.roll_width_m) opt.selected = true;
            previewSelect.appendChild(opt);
        });

        previewSelect.onchange = () => {
            const selectedW = parseFloat(previewSelect.value);
            const targetComp = currentQuoteResult.comparisons.find(c => c.roll_width_m === selectedW);
            if (targetComp) drawStripsOnCanvas(targetComp);
        };

        drawStripsOnCanvas(rollResult);
    }

    function drawStripsOnCanvas(comp) {
        const rollCanvas = document.getElementById("rollCanvas");
        rollCanvas.innerHTML = "";

        comp.strips.forEach(strip => {
            const div = document.createElement("div");
            div.className = "strip-item-preview";
            div.innerHTML = `
                <span><strong>${strip.glass_label}</strong> (${strip.strip_width_cm}cm × ${strip.strip_height_cm}cm) ${strip.is_spliced ? '<small class="badge badge-info">Empalme</small>' : ''}</span>
                <span>Largo cortado: <strong>${strip.cut_length_cm} cm</strong></span>
            `;
            rollCanvas.appendChild(div);
        });
    }

    // Modal Export Text Summary
    btnExportSummary.addEventListener("click", () => {
        if (!currentQuoteResult) {
            alert("Primero calcula una cotización para exportar el resumen.");
            return;
        }

        const best = currentQuoteResult.comparisons[0];
        let text = `====================================\n`;
        text += `   SIS WINDOW FILMS - COTIZACIÓN    \n`;
        text += `====================================\n\n`;
        text += `• Superficie Neta de Vidrios: ${currentQuoteResult.total_net_surface_m2.toFixed(2)} m²\n`;
        text += `• Rollo Recomendado: ${best.roll_width_m} m\n`;
        text += `• Metros Lineales Requeridos: ${best.linear_meters.toFixed(2)} m\n`;
        text += `• Película Total Requerida: ${best.total_film_m2.toFixed(2)} m²\n`;
        text += `• Porcentaje de Merma: ${best.waste_percentage.toFixed(1)}%\n\n`;

        text += `--- COMPARATIVA DE ANCHOS ---\n`;
        currentQuoteResult.comparisons.forEach(c => {
            text += `Rollo ${c.roll_width_m}m: ${c.linear_meters.toFixed(2)} m.l. (${c.total_film_m2.toFixed(2)} m² película)\n`;
        });

        if (currentQuoteResult.combined_option) {
            text += `\n--- ESTRATEGIA COMBINADA ---\n`;
            text += `Total Metros Lineales: ${currentQuoteResult.combined_option.total_linear_meters.toFixed(2)} m\n`;
            text += `Total Película: ${currentQuoteResult.combined_option.total_film_m2.toFixed(2)} m²\n`;
        }

        exportTextarea.value = text;
        exportModal.classList.remove("hidden");
    });

    btnCloseModal.addEventListener("click", () => exportModal.classList.add("hidden"));
    btnCopyExport.addEventListener("click", () => {
        exportTextarea.select();
        navigator.clipboard.writeText(exportTextarea.value);
        btnCopyExport.innerHTML = `<i class="fa-solid fa-check"></i> ¡Copiado!`;
        setTimeout(() => {
            btnCopyExport.innerHTML = `<i class="fa-solid fa-copy"></i> Copiar al Portapapeles`;
        }, 2000);
    });
});
