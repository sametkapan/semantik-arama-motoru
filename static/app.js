// Web arayüzü: REST API ile konuşan sade JavaScript (framework yok).

const $ = (id) => document.getElementById(id);

function toast(message, type = "") {
  const el = $("toast");
  el.textContent = message;
  el.className = `toast show ${type}`;
  clearTimeout(el._timer);
  el._timer = setTimeout(() => (el.className = "toast"), 3500);
}

// Tüm API çağrıları buradan geçer; hata gelirse sunucunun mesajı gösterilir.
async function api(path, options = {}) {
  const res = await fetch(path, options);
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "İstek doğrulanamadı.";
    throw new Error(detail);
  }
  return data;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function formatSize(bytes) {
  return bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(1)} KB` : `${(bytes / 1048576).toFixed(1)} MB`;
}

// ------------------------------------------------------------- istatistikler
async function loadStats() {
  try {
    const s = await api("/api/health");
    $("stat-docs").textContent = s.documents;
    $("stat-chunks").textContent = s.chunks;
    $("stat-model").textContent = `${s.model} · ${s.dimension} boyut`;
  } catch {
    $("stat-model").textContent = "sunucuya ulaşılamıyor";
  }
}

// ------------------------------------------------------------- belgeler
async function loadDocuments() {
  const docs = await api("/api/documents");
  const list = $("doc-list");
  const filter = $("doc-filter");
  const selected = filter.value;

  list.innerHTML = "";
  filter.innerHTML = '<option value="">Tüm belgeler</option>';
  $("doc-empty").style.display = docs.length ? "none" : "block";

  for (const d of docs) {
    const li = document.createElement("li");
    li.innerHTML = `
      <div>
        <div class="doc-name"><span class="badge">${d.file_type}</span>${escapeHtml(d.filename)}</div>
        <div class="doc-meta">${d.chunk_count} parça · ${formatSize(d.size_bytes)}</div>
      </div>
      <button class="icon-btn" title="Sil">✕</button>`;
    li.querySelector("button").onclick = () => deleteDocument(d);
    list.appendChild(li);

    const opt = document.createElement("option");
    opt.value = d.id;
    opt.textContent = d.filename;
    filter.appendChild(opt);
  }
  if ([...filter.options].some((o) => o.value === selected)) filter.value = selected;
  loadStats();
}

async function uploadFiles(files) {
  const status = $("upload-status");
  for (const file of files) {
    status.textContent = `"${file.name}" işleniyor (metin çıkarma → parçalama → embedding)…`;
    const form = new FormData();
    form.append("file", file);
    try {
      const doc = await api("/api/documents", { method: "POST", body: form });
      toast(`"${doc.filename}" yüklendi: ${doc.chunk_count} parça`, "ok");
    } catch (err) {
      toast(err.message, "error");
    }
  }
  status.textContent = "";
  await loadDocuments();
}

async function deleteDocument(doc) {
  if (!confirm(`"${doc.filename}" silinsin mi?`)) return;
  try {
    await api(`/api/documents/${doc.id}`, { method: "DELETE" });
    toast("Belge silindi", "ok");
    await loadDocuments();
  } catch (err) {
    toast(err.message, "error");
  }
}

// ------------------------------------------------------------- arama
async function search(event) {
  event.preventDefault();
  const query = $("query").value.trim();
  if (!query) return toast("Lütfen bir arama metni yazın.", "error");

  const button = event.submitter || document.querySelector("#search-form button");
  button.disabled = true;
  try {
    const body = {
      query,
      top_k: Number($("top-k").value),
      document_id: $("doc-filter").value || null,
      only_relevant: $("only-relevant").checked,
    };
    const data = await api("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    renderResults(data);
  } catch (err) {
    toast(err.message, "error");
  } finally {
    button.disabled = false;
  }
}

function renderResults(data) {
  const box = $("results");
  const hiddenText = data.filtered_out ? ` · ${data.filtered_out} düşük skorlu gizlendi` : "";
  $("took").textContent = `${data.results.length} sonuç${hiddenText} · ${data.took_ms} ms`;
  if (!data.results.length) {
    box.innerHTML = data.filtered_out
      ? `<div class="placeholder"><p><b>İlgili sonuç bulunamadı.</b><br>
         Belgelerde bu soruyla yeterince benzer bir bölüm yok. ${data.filtered_out} düşük skorlu sonucu görmek için
         "Yalnızca ilgili sonuçlar" seçeneğini kapatabilirsiniz.</p></div>`
      : '<div class="placeholder"><p>Sonuç yok. Önce belge yükleyin.</p></div>';
    return;
  }
  box.innerHTML = data.results
    .map((r, i) => {
      const pct = Math.max(0, Math.round(r.score * 100));
      const page = r.page ? ` · Sayfa ${r.page}` : "";
      return `
      <article class="result">
        <div class="result-head">
          <div class="result-src"><span class="rank">#${i + 1}</span>${escapeHtml(r.filename)}
            <span>· Parça ${r.chunk_index + 1}${page}</span></div>
          <div class="score" title="Kosinüs benzerliği">
            <div class="score-bar"><div style="width:${pct}%"></div></div>${r.score.toFixed(3)}
          </div>
        </div>
        <p>${escapeHtml(r.text)}</p>
      </article>`;
    })
    .join("") +
    (data.filtered_out
      ? `<p class="hidden-note">${data.filtered_out} düşük skorlu sonuç ilgililik eşiği nedeniyle gizlendi.</p>`
      : "");
}

// ------------------------------------------------------------- olaylar
const dz = $("dropzone");
dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("drag"); });
dz.addEventListener("dragleave", () => dz.classList.remove("drag"));
dz.addEventListener("drop", (e) => {
  e.preventDefault();
  dz.classList.remove("drag");
  uploadFiles(e.dataTransfer.files);
});
$("file-input").addEventListener("change", (e) => {
  uploadFiles(e.target.files);
  e.target.value = "";
});
$("search-form").addEventListener("submit", search);
$("only-relevant").addEventListener("change", () => {
  if ($("query").value.trim()) $("search-form").requestSubmit();
});

loadDocuments().catch(() => toast("Sunucuya bağlanılamadı", "error"));
