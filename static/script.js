(() => {
  const fileInput = document.getElementById("fileInput");
  const uploadBtn = document.getElementById("uploadBtn");
  const uploadStatus = document.getElementById("uploadStatus");
  const cardIndex = document.getElementById("cardIndex");
  const emptyShelf = document.getElementById("emptyShelf");
  const activeDocLabel = document.getElementById("activeDocLabel");
  const entries = document.getElementById("entries");
  const askForm = document.getElementById("askForm");
  const questionInput = document.getElementById("questionInput");
  const askBtn = document.getElementById("askBtn");

  let activeDocId = null;

  // ---------- Upload ----------
  uploadBtn.addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];
    if (!file) return;

    uploadStatus.textContent = `Reading ${file.name}…`;
    uploadStatus.classList.remove("error");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/upload", { method: "POST", body: formData });
      const data = await res.json();

      if (!res.ok) {
        uploadStatus.textContent = data.error || "Upload failed.";
        uploadStatus.classList.add("error");
        return;
      }

      addCardToShelf(data.id, data.name);
      uploadStatus.textContent = `Added — ${data.chunk_count} sections indexed.`;
      selectDocument(data.id, data.name);
    } catch (err) {
      uploadStatus.textContent = "Something went wrong uploading that file.";
      uploadStatus.classList.add("error");
    } finally {
      fileInput.value = "";
    }
  });

  function addCardToShelf(id, name) {
    emptyShelf.style.display = "none";

    const card = document.createElement("button");
    card.className = "index-card";
    card.dataset.id = id;
    card.innerHTML = `<span class="tab"></span><span class="card-name">${escapeHtml(name)}</span>`;
    card.addEventListener("click", () => selectDocument(id, name));
    cardIndex.appendChild(card);
  }

  // ---------- Selecting a document ----------
  cardIndex.querySelectorAll(".index-card").forEach((card) => {
    const id = card.dataset.id;
    const name = card.querySelector(".card-name").textContent;
    card.addEventListener("click", () => selectDocument(id, name));
  });

  function selectDocument(id, name) {
    activeDocId = id;
    activeDocLabel.textContent = name;

    cardIndex.querySelectorAll(".index-card").forEach((card) => {
      card.classList.toggle("active", card.dataset.id === id);
    });

    entries.innerHTML = "";
    questionInput.disabled = false;
    askBtn.disabled = false;
    questionInput.focus();
  }

  // ---------- Asking questions ----------
  askForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const question = questionInput.value.trim();
    if (!question || !activeDocId) return;

    appendQuestion(question);
    questionInput.value = "";
    askBtn.disabled = true;

    const loadingEl = appendLoadingAnswer();

    try {
      const res = await fetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ doc_id: activeDocId, question }),
      });
      const data = await res.json();

      if (!res.ok) {
        loadingEl.textContent = data.error || "Something went wrong.";
        loadingEl.classList.add("error");
        return;
      }

      loadingEl.classList.remove("loading");
      loadingEl.textContent = data.answer;
    } catch (err) {
      loadingEl.textContent = "Couldn't reach the server. Try again.";
    } finally {
      askBtn.disabled = false;
      questionInput.focus();
      entries.scrollTop = entries.scrollHeight;
    }
  });

  function appendQuestion(question) {
    const q = document.createElement("div");
    q.className = "entry-q";
    q.innerHTML = `<span class="mark">Q.</span>${escapeHtml(question)}`;
    entries.appendChild(q);
    entries.scrollTop = entries.scrollHeight;
  }

  function appendLoadingAnswer() {
    const wrap = document.createElement("div");
    wrap.className = "entry-a-wrap";
    const a = document.createElement("span");
    a.className = "entry-a loading";
    a.textContent = "thinking…";
    wrap.appendChild(a);
    entries.appendChild(wrap);
    entries.scrollTop = entries.scrollHeight;
    return a;
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }
})();
