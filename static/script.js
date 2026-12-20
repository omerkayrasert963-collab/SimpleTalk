document.addEventListener("DOMContentLoaded", () => {
    const BASE_TITLE = document.title;

    // --- 0. TEMA GEÇİŞİ (Karanlık / Aydınlık) ---
    const htmlEl = document.documentElement;
    const themeBtn = document.getElementById("theme-toggle");
    const savedTheme = localStorage.getItem("simpletalk_theme") || "dark";
    htmlEl.setAttribute("data-theme", savedTheme);
    if (themeBtn) themeBtn.textContent = savedTheme === "dark" ? "🌙" : "☀️";

    themeBtn?.addEventListener("click", () => {
        const current = htmlEl.getAttribute("data-theme");
        const next = current === "dark" ? "light" : "dark";
        htmlEl.setAttribute("data-theme", next);
        localStorage.setItem("simpletalk_theme", next);
        themeBtn.textContent = next === "dark" ? "🌙" : "☀️";
        playSound("click");
        showToast(next === "dark" ? "Karanlık tema açıldı 🌙" : "Aydınlık tema açıldı ☀️");
    });

    // --- 1. SES EFEKTLERİ (Web Audio API) ---
    let soundEnabled = true;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    let audioCtx = null;

    function playSound(type) {
        if (!soundEnabled || !AudioCtx) return;
        if (!audioCtx) audioCtx = new AudioCtx();
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        const now = audioCtx.currentTime;

        if (type === "like") {
            osc.type = "sine";
            osc.frequency.setValueAtTime(520, now);
            osc.frequency.exponentialRampToValueAtTime(880, now + 0.12);
            gain.gain.setValueAtTime(0.15, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.15);
            osc.start(now); osc.stop(now + 0.15);
        } else if (type === "post") {
            osc.type = "triangle";
            osc.frequency.setValueAtTime(340, now);
            osc.frequency.exponentialRampToValueAtTime(680, now + 0.18);
            gain.gain.setValueAtTime(0.18, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.2);
            osc.start(now); osc.stop(now + 0.2);
        } else if (type === "msg") {
            osc.type = "sine";
            osc.frequency.setValueAtTime(660, now);
            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.09);
            osc.start(now); osc.stop(now + 0.09);
        } else if (type === "click") {
            osc.type = "sine";
            osc.frequency.setValueAtTime(420, now);
            gain.gain.setValueAtTime(0.07, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.05);
            osc.start(now); osc.stop(now + 0.05);
        } else if (type === "delete") {
            osc.type = "sawtooth";
            osc.frequency.setValueAtTime(240, now);
            osc.frequency.exponentialRampToValueAtTime(110, now + 0.14);
            gain.gain.setValueAtTime(0.08, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.15);
            osc.start(now); osc.stop(now + 0.15);
        } else if (type === "notif") {
            osc.type = "triangle";
            osc.frequency.setValueAtTime(700, now);
            osc.frequency.setValueAtTime(920, now + 0.08);
            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.22);
            osc.start(now); osc.stop(now + 0.22);
        }
    }

    document.getElementById("sound-toggle")?.addEventListener("click", (e) => {
        soundEnabled = !soundEnabled;
        e.target.textContent = soundEnabled ? "🔊" : "🔇";
        showToast(soundEnabled ? "Ses efektleri açıldı" : "Ses efektleri kapatıldı");
    });

    function showToast(msg) {
        const container = document.getElementById("toast-container");
        if (!container) return;
        const el = document.createElement("div");
        el.className = "toast";
        el.textContent = msg;
        container.appendChild(el);
        setTimeout(() => el.remove(), 3000);
    }

    function showDebugToast(msg) {
        if (getDevSettings().debugToasts) {
            showToast(`🛠️ ${msg}`);
        }
    }

    function renderSkeletons(container, count = 2) {
        if (!container) return;
        container.innerHTML = Array.from({ length: count }).map(() => `
            <div class="skeleton-card glass">
                <div class="skeleton-row">
                    <div class="skeleton-circle"></div>
                    <div style="flex:1;">
                        <div class="skeleton-line short"></div>
                        <div class="skeleton-line" style="width:25%;"></div>
                    </div>
                </div>
                <div class="skeleton-line"></div>
                <div class="skeleton-box"></div>
            </div>
        `).join("");
    }

    // --- 2. SÜRÜKLENEBİLİR YUVARLAK HESAP BALONU & MENÜ ---
    const bubble = document.getElementById("floating-account");
    const accountMenu = document.getElementById("account-menu");
    let isDragging = false, moved = false, startX = 0, startY = 0, origX = 0, origY = 0;

    bubble?.querySelectorAll("img").forEach(img => {
        img.draggable = false;
    });

    function positionAccountMenu() {
        if (!bubble || !accountMenu) return;
        const bRect = bubble.getBoundingClientRect();
        accountMenu.style.right = "auto";
        accountMenu.style.bottom = "auto";

        const menuW = accountMenu.offsetWidth || 268;
        const menuH = accountMenu.offsetHeight || 340;

        let left = bRect.left + bRect.width / 2 - menuW / 2;
        let top = bRect.bottom + 10;

        if (top + menuH > window.innerHeight - 10) {
            top = bRect.top - menuH - 10;
        }

        left = Math.max(10, Math.min(window.innerWidth - menuW - 10, left));
        top = Math.max(10, Math.min(window.innerHeight - menuH - 10, top));

        accountMenu.style.left = `${left}px`;
        accountMenu.style.top = `${top}px`;
    }

    function resetBubblePosition() {
        if (!bubble) return;
        bubble.style.left = "auto";
        bubble.style.top = "auto";
        bubble.style.right = "28px";
        bubble.style.bottom = "28px";
        playSound("click");
        showToast("Hesap balonu varsayılan konuma alındı.");
        if (accountMenu && !accountMenu.classList.contains("hidden")) {
            positionAccountMenu();
        }
    }

    bubble?.addEventListener("pointerdown", (e) => {
        if (e.button !== 0 && e.pointerType === "mouse") return;
        isDragging = true;
        moved = false;
        const rect = bubble.getBoundingClientRect();
        startX = e.clientX;
        startY = e.clientY;
        origX = rect.left;
        origY = rect.top;
    });

    window.addEventListener("pointermove", (e) => {
        if (!isDragging || !bubble) return;
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        if (Math.abs(dx) > 4 || Math.abs(dy) > 4) moved = true;
        if (!moved) return;

        const maxX = Math.max(8, window.innerWidth - bubble.offsetWidth - 8);
        const maxY = Math.max(8, window.innerHeight - bubble.offsetHeight - 8);
        bubble.style.left = `${Math.max(8, Math.min(maxX, origX + dx))}px`;
        bubble.style.top = `${Math.max(8, Math.min(maxY, origY + dy))}px`;
        bubble.style.right = "auto";
        bubble.style.bottom = "auto";

        if (accountMenu && !accountMenu.classList.contains("hidden")) {
            positionAccountMenu();
        }
    });

    function finishBubblePointer() {
        if (!isDragging) return;
        const wasClick = !moved;
        isDragging = false;
        if (wasClick && accountMenu) {
            playSound("click");
            accountMenu.classList.toggle("hidden");
            if (!accountMenu.classList.contains("hidden")) {
                positionAccountMenu();
            }
        }
    }

    window.addEventListener("pointerup", finishBubblePointer);
    window.addEventListener("pointercancel", finishBubblePointer);
    window.addEventListener("resize", () => {
        if (accountMenu && !accountMenu.classList.contains("hidden")) {
            positionAccountMenu();
        }
    });

    document.getElementById("reset-bubble-pos-btn")?.addEventListener("click", resetBubblePosition);
    document.getElementById("reset-bubble-pos-btn-guest")?.addEventListener("click", resetBubblePosition);

    const STATUS_KEY = "simpletalk_account_status";
    const statusSelect = document.getElementById("account-status-select");
    const savedStatus = localStorage.getItem(STATUS_KEY) || "online";
    if (statusSelect) statusSelect.value = savedStatus;

    statusSelect?.addEventListener("change", () => {
        localStorage.setItem(STATUS_KEY, statusSelect.value);
        const labels = {
            online: "Çevrimiçi ●",
            dnd: "Rahatsız Etme 🌙",
            invisible: "Görünmez 👻"
        };
        playSound("click");
        showToast(`Durum güncellendi: ${labels[statusSelect.value] || statusSelect.value}`);
    });

    document.getElementById("account-username-display")?.addEventListener("click", async () => {
        const handle = document.getElementById("account-username-display")?.textContent?.trim();
        if (!handle) return;
        try {
            await navigator.clipboard.writeText(handle);
            playSound("notif");
            showToast(`${handle} panoya kopyalandı!`);
        } catch {
            showToast("Kullanıcı adı kopyalanamadı.");
        }
    });

    // --- 3. SEKME GEÇİŞLERİ ---
    document.querySelectorAll(".nav-tab").forEach(btn => {
        btn.addEventListener("click", () => {
            playSound("click");
            document.querySelectorAll(".nav-tab").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(t => t.classList.add("hidden"));
            btn.classList.add("active");
            const target = document.getElementById(btn.dataset.tab);
            target?.classList.remove("hidden");

            if (btn.dataset.tab === "feed-tab") {
                stopAutoRefresh();
                loadPosts("post");
            }
            if (btn.dataset.tab === "shorts-tab") {
                stopAutoRefresh();
                loadPosts("short");
            }
            if (btn.dataset.tab === "groups-tab") {
                loadGroups();
            }
        });
    });

    // --- 4. HESAP, OTURUM, PROFİL & HESAP BİLGİLERİ ---
    let currentUser = null;
    let currentAvatar = "";
    let currentBio = "";
    const authModal = document.getElementById("auth-modal");
    const loginForm = document.getElementById("login-form");
    const registerForm = document.getElementById("register-form");
    const regPassword = document.getElementById("reg-password");
    const strengthText = document.getElementById("password-strength");
    const allowWeak = document.getElementById("allow-weak-password");
    let currentStrength = "weak";

    async function checkMe() {
        const res = await fetch("/api/me");
        const data = await res.json();
        currentUser = data.username;
        currentAvatar = data.avatar || "";
        currentBio = data.bio || "";

        const initials = document.getElementById("account-initials");
        const bubbleImg = document.getElementById("account-avatar-img");
        const menuImg = document.getElementById("menu-avatar-img");
        const bioDisplay = document.getElementById("account-bio-display");
        const loggedOut = document.getElementById("logged-out-view");
        const loggedIn = document.getElementById("logged-in-view");

        if (currentUser) {
            document.getElementById("account-username-display").textContent = `@${currentUser}`;
            bioDisplay.textContent = currentBio || "Henüz biyografi eklenmemiş.";
            if (currentAvatar) {
                bubbleImg.src = currentAvatar;
                bubbleImg.draggable = false;
                bubbleImg.classList.remove("hidden");
                initials.classList.add("hidden");
                menuImg.src = currentAvatar;
                menuImg.classList.remove("hidden");
            } else {
                initials.textContent = currentUser.slice(0, 2).toUpperCase();
                initials.classList.remove("hidden");
                bubbleImg.classList.add("hidden");
                menuImg.classList.add("hidden");
            }
            loggedOut.classList.add("hidden");
            loggedIn.classList.remove("hidden");
        } else {
            initials.textContent = "?";
            initials.classList.remove("hidden");
            bubbleImg.classList.add("hidden");
            loggedOut.classList.remove("hidden");
            loggedIn.classList.add("hidden");
        }
    }

    function openLoginModal() {
        accountMenu?.classList.add("hidden");
        authModal?.classList.remove("hidden");
        loginForm?.classList.remove("hidden");
        registerForm?.classList.add("hidden");
    }

    document.getElementById("open-login-btn")?.addEventListener("click", openLoginModal);
    document.getElementById("switch-account-btn")?.addEventListener("click", openLoginModal);

    document.getElementById("open-register-btn")?.addEventListener("click", () => {
        accountMenu?.classList.add("hidden");
        authModal?.classList.remove("hidden");
        registerForm?.classList.remove("hidden");
        loginForm?.classList.add("hidden");
    });

    document.getElementById("close-modal")?.addEventListener("click", () => authModal?.classList.add("hidden"));

    // Hesap Bilgileri (Kullanıcı Adı ve Şifre)
    const accountInfoModal = document.getElementById("account-info-modal");
    document.getElementById("open-account-info-btn")?.addEventListener("click", () => {
        if (!currentUser) return showToast("Önce giriş yapmalısın.");
        accountMenu?.classList.add("hidden");
        document.getElementById("info-username-input").value = currentUser;
        document.getElementById("info-current-password").value = "";
        document.getElementById("info-new-password").value = "";
        accountInfoModal?.classList.remove("hidden");
        playSound("click");
    });

    document.getElementById("close-account-info-modal")?.addEventListener("click", () => {
        accountInfoModal?.classList.add("hidden");
    });

    document.getElementById("account-info-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const nextUsername = document.getElementById("info-username-input")?.value.trim() || "";
        const currentPassword = document.getElementById("info-current-password")?.value || "";
        const newPassword = document.getElementById("info-new-password")?.value || "";

        const res = await fetch("/api/account", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: nextUsername,
                current_password: currentPassword,
                new_password: newPassword
            })
        });
        const data = await res.json();
        if (data.success) {
            playSound("notif");
            showToast("Hesap bilgileri güncellendi ✅");
            accountInfoModal?.classList.add("hidden");
            await checkMe();
            loadPosts("post");
        } else {
            showToast(data.message || "Güncelleme başarısız.");
        }
    });

    // Profil Düzenleme Modal
    const profileModal = document.getElementById("profile-modal");
    const editAvatarPreview = document.getElementById("edit-avatar-preview");
    const profileAvatarInput = document.getElementById("profile-avatar-input");
    const profileBioInput = document.getElementById("profile-bio-input");
    let selectedAvatarBase64 = null;

    document.getElementById("open-profile-btn")?.addEventListener("click", async () => {
        accountMenu?.classList.add("hidden");
        profileModal?.classList.remove("hidden");
        if (profileBioInput) profileBioInput.value = currentBio;
        selectedAvatarBase64 = null;
        if (currentAvatar && editAvatarPreview) {
            editAvatarPreview.src = currentAvatar;
            editAvatarPreview.classList.remove("hidden");
        } else if (editAvatarPreview) {
            editAvatarPreview.classList.add("hidden");
        }

        const statSaved = document.getElementById("stat-saved");
        const statFav = document.getElementById("stat-favorites");
        if (statSaved) statSaved.textContent = getSavedIds().length;
        if (statFav) statFav.textContent = getFavoriteIds().length;
        try {
            const [pRes, gRes] = await Promise.all([fetch("/api/posts?type=post"), fetch("/api/groups")]);
            const posts = await pRes.json();
            const groups = await gRes.json();
            const statPosts = document.getElementById("stat-posts");
            const statGroups = document.getElementById("stat-groups");
            if (statPosts) statPosts.textContent = posts.filter(p => p.username === currentUser).length;
            if (statGroups) statGroups.textContent = groups.filter(g => g.joined).length;
        } catch {}
    });

    document.getElementById("close-profile-modal")?.addEventListener("click", () => {
        profileModal?.classList.add("hidden");
    });

    profileAvatarInput?.addEventListener("change", (e) => {
        const file = e.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (ev) => {
            selectedAvatarBase64 = ev.target.result;
            if (editAvatarPreview) {
                editAvatarPreview.src = selectedAvatarBase64;
                editAvatarPreview.classList.remove("hidden");
            }
        };
        reader.readAsDataURL(file);
    });

    document.getElementById("save-profile-btn")?.addEventListener("click", async () => {
        const res = await fetch("/api/profile", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                bio: profileBioInput?.value.trim() || "",
                avatar: selectedAvatarBase64 !== null ? selectedAvatarBase64 : currentAvatar
            })
        });
        const data = await res.json();
        if (res.ok && data.success) {
            playSound("notif");
            showToast("Profil güncellendi! ✨");
            profileModal?.classList.add("hidden");
            checkMe();
        } else {
            showToast(data.message || "Profil kaydedilemedi.");
            showDebugToast("POST /api/profile başarısız");
        }
    });

    regPassword?.addEventListener("input", () => {
        const v = regPassword.value;
        if (!strengthText) return;
        strengthText.className = "strength-text";
        if (v.length < 6) {
            strengthText.textContent = "Şifre gücü: Zayıf";
            strengthText.classList.add("strength-weak");
            currentStrength = "weak";
        } else if (/[A-Z]/.test(v) && /[0-9]/.test(v) && v.length >= 8) {
            strengthText.textContent = "Şifre gücü: Güçlü 💪";
            strengthText.classList.add("strength-strong");
            currentStrength = "strong";
        } else {
            strengthText.textContent = "Şifre gücü: Orta";
            strengthText.classList.add("strength-medium");
            currentStrength = "medium";
        }
    });

    registerForm?.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (currentStrength === "weak" && !allowWeak?.checked) {
            showToast("Güçlü şifre girin veya 'Zayıf şifreyi yine de kullan'ı işaretleyin.");
            return;
        }
        const res = await fetch("/api/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: document.getElementById("reg-username")?.value,
                password: regPassword?.value
            })
        });
        const data = await res.json();
        if (data.success) {
            playSound("notif");
            showToast(`Hoş geldin @${data.username}!`);
            authModal?.classList.add("hidden");
            registerForm.reset();
            checkMe();
        } else {
            showToast(data.message);
        }
    });

    loginForm?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const res = await fetch("/api/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: document.getElementById("login-username")?.value,
                password: document.getElementById("login-password")?.value
            })
        });
        const data = await res.json();
        if (data.success) {
            playSound("post");
            showToast(`Giriş yapıldı: @${data.username}`);
            authModal?.classList.add("hidden");
            loginForm.reset();
            checkMe();
        } else {
            showToast(data.message);
        }
    });

    document.getElementById("logout-btn")?.addEventListener("click", async () => {
        await fetch("/api/logout", { method: "POST" });
        accountMenu?.classList.add("hidden");
        showToast("Çıkış yapıldı.");
        checkMe();
    });

    // --- 5. GÖNDERİLER, SHORTS & SÜRÜKLE-BIRAK ---
    const postCreatorCard = document.getElementById("post-creator-card");
    const postMediaInput = document.getElementById("post-media");
    const postFileNameEl = document.getElementById("post-file-name");

    postMediaInput?.addEventListener("change", (e) => {
        if (postFileNameEl) postFileNameEl.textContent = e.target.files[0]?.name || "";
    });

    document.getElementById("short-file")?.addEventListener("change", (e) => {
        const el = document.getElementById("short-file-name");
        if (el) el.textContent = e.target.files[0]?.name || "";
    });

    if (postCreatorCard && postMediaInput) {
        ["dragenter", "dragover"].forEach(evName => {
            postCreatorCard.addEventListener(evName, (e) => {
                e.preventDefault();
                postCreatorCard.classList.add("drag-over");
            });
        });
        ["dragleave", "drop"].forEach(evName => {
            postCreatorCard.addEventListener(evName, (e) => {
                e.preventDefault();
                postCreatorCard.classList.remove("drag-over");
            });
        });
        postCreatorCard.addEventListener("drop", (e) => {
            const droppedFiles = e.dataTransfer?.files;
            if (!droppedFiles || !droppedFiles.length) return;
            const dt = new DataTransfer();
            dt.items.add(droppedFiles[0]);
            postMediaInput.files = dt.files;
            if (postFileNameEl) postFileNameEl.textContent = droppedFiles[0].name;
            playSound("click");
            showToast(`Dosya eklendi: ${droppedFiles[0].name}`);
        });
    }

    async function loadPosts(type = "post") {
        const list = document.getElementById(type === "post" ? "feed-list" : "shorts-list");
        if (!list) return;
        renderSkeletons(list, type === "post" ? 2 : 3);

        try {
            const res = await fetch(`/api/posts?type=${type}`);
            const posts = await res.json();
            list.innerHTML = "";

            if (posts.length === 0) {
                list.innerHTML = `<div class="card glass muted">Henüz ${type === "post" ? "gönderi" : "Shorts"} yok. İlkini sen paylaş!</div>`;
                return;
            }

            posts.forEach(p => {
                const card = document.createElement("article");
                card.className = type === "short" ? "card glass short-card" : "card glass";
                card.dataset.postId = p.id;

                let mediaHtml = "";
                if (p.media_url) {
                    const isVideo = /\.(mp4|webm|mov)$/i.test(p.media_url) || p.media_url.startsWith("data:video/");
                    mediaHtml = isVideo
                        ? `<video src="${p.media_url}" controls class="post-media-preview"></video>`
                        : `<img src="${p.media_url}" class="post-media-preview" alt="Gönderi medyası">`;
                }

                const avatarHtml = p.avatar
                    ? `<img src="${p.avatar}" alt="${p.username}">`
                    : p.username.slice(0, 2).toUpperCase();

                const editBtnHtml = (currentUser && p.username === currentUser)
                    ? `<button type="button" class="delete-mini-btn edit-post-btn" data-id="${p.id}" data-type="${type}" title="Gönderiyi Düzenle">✏️</button>`
                    : "";

                const deleteBtnHtml = (currentUser && p.username === currentUser)
                    ? `<button type="button" class="delete-mini-btn delete-post-btn" data-id="${p.id}" data-type="${type}" title="Gönderiyi Sil">🗑️</button>`
                    : "";

                const editedBadge = p.edited ? ` <span class="muted small">(düzenlendi)</span>` : "";

                const commentsHtml = (p.comments || []).map(c =>
                    `<div class="comment-item"><strong class="clickable-username" data-username="${c.username}">@${c.username}:</strong> ${c.text}</div>`
                ).join("");

                card.innerHTML = `
                    <div class="post-header">
                        <div class="post-header-left">
                            <div class="avatar">${avatarHtml}</div>
                            <div>
                                <strong class="clickable-username" data-username="${p.username}">@${p.username}</strong>
                                <div class="muted small">${p.created_at}${editedBadge}</div>
                            </div>
                        </div>
                        <div class="post-header-actions">${editBtnHtml}${deleteBtnHtml}</div>
                    </div>
                    <p class="post-content-text">${p.content}</p>
                    ${mediaHtml}
                    <div class="post-footer">
                        <button class="action-btn" data-act="like" data-id="${p.id}">❤️ <span>${p.likes}</span></button>
                        <button class="action-btn" data-act="favorite" data-id="${p.id}">⭐ <span>${p.favorites || 0}</span></button>
                        <button class="action-btn" data-act="toggle-comment" data-id="${p.id}">💬 ${p.comments.length}</button>
                        <button class="action-btn" data-act="share" data-id="${p.id}">🔗 <span>${p.shares}</span></button>
                        <button class="action-btn" data-act="save" data-id="${p.id}">🔖 <span>${p.saves}</span></button>
                    </div>
                    <div class="comments-box hidden" id="comments-${p.id}">
                        <div class="comments-list">${commentsHtml}</div>
                        <div class="comment-form">
                            <input type="text" class="input-field comment-input" placeholder="Yorum yaz..." style="margin:0;">
                            <button class="btn btn-primary send-comment-btn" data-id="${p.id}">Gönder</button>
                        </div>
                    </div>
                `;
                list.appendChild(card);
            });

            if (type === "post") {
                applyFeedSearchAndFilter();
            }
        } catch {
            list.innerHTML = `<div class="card glass muted">İçerikler yüklenirken hata oluştu.</div>`;
            showDebugToast("GET /api/posts başarısız");
        }
    }

    document.getElementById("share-post-btn")?.addEventListener("click", async () => {
        const text = document.getElementById("post-input")?.value.trim() || "";
        const file = postMediaInput?.files[0];
        if (!text && !file) return showToast("Bir şeyler yaz veya dosya seç.");

        const formData = new FormData();
        formData.append("content", text);
        formData.append("post_type", "post");
        if (file) formData.append("media", file);

        await fetch("/api/posts", { method: "POST", body: formData });
        playSound("post");
        localStorage.removeItem(DRAFT_KEY);
        if (document.getElementById("post-input")) document.getElementById("post-input").value = "";
        if (postMediaInput) postMediaInput.value = "";
        if (postFileNameEl) postFileNameEl.textContent = "";
        showToast("Gönderi paylaşıldı!");
        loadPosts("post");
    });

    document.getElementById("upload-short-btn")?.addEventListener("click", async () => {
        const caption = document.getElementById("short-caption")?.value.trim() || "";
        const file = document.getElementById("short-file")?.files[0];
        if (!file) return showToast("Lütfen bir video dosyası seç.");

        const formData = new FormData();
        formData.append("content", caption);
        formData.append("post_type", "short");
        formData.append("media", file);

        await fetch("/api/posts", { method: "POST", body: formData });
        playSound("post");
        if (document.getElementById("short-caption")) document.getElementById("short-caption").value = "";
        if (document.getElementById("short-file")) document.getElementById("short-file").value = "";
        if (document.getElementById("short-file-name")) document.getElementById("short-file-name").textContent = "";
        showToast("Shorts yayınlandı! 🎬");
        loadPosts("short");
    });

    // Gönderi Düzenleme (Backend PUT /api/posts/<id>)
    document.body.addEventListener("click", async (e) => {
        const editBtn = e.target.closest(".edit-post-btn");
        if (!editBtn) return;
        const id = editBtn.dataset.id;
        const pType = editBtn.dataset.type || "post";
        const card = editBtn.closest("article.card");
        const pEl = card?.querySelector(".post-content-text");
        const currentTxt = pEl?.textContent || "";
        const nextTxt = prompt("Gönderi metnini düzenle:", currentTxt);
        if (!nextTxt || !nextTxt.trim() || nextTxt.trim() === currentTxt) return;

        const res = await fetch(`/api/posts/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content: nextTxt.trim() })
        });
        const data = await res.json();
        if (res.ok && data.success) {
            playSound("click");
            showToast("Gönderi güncellendi ✏️");
            loadPosts(pType);
        } else {
            showToast(data.message || "Gönderi düzenlenemedi.");
        }
    });

    // Beğen / Favori / Yorum / Paylaş / Kaydet / Gönderi Sil
    document.body.addEventListener("click", async (e) => {
        const delPostBtn = e.target.closest(".delete-post-btn");
        if (delPostBtn) {
            const id = delPostBtn.dataset.id;
            const pType = delPostBtn.dataset.type || "post";
            if (!confirm("Bu gönderiyi silmek istediğine emin misin?")) return;
            const res = await fetch(`/api/posts/${id}`, { method: "DELETE" });
            const data = await res.json();
            if (res.ok && data.success) {
                playSound("delete");
                showToast("Gönderi silindi 🗑️");
                loadPosts(pType);
            } else {
                showToast(data.message || "Gönderi silinemedi.");
            }
            return;
        }

        const btn = e.target.closest("[data-act]");
        if (btn) {
            const id = btn.dataset.id;
            const act = btn.dataset.act;
            if (act === "toggle-comment") {
                playSound("click");
                document.getElementById(`comments-${id}`)?.classList.toggle("hidden");
                return;
            }
            if (act === "share") {
                return;
            }
            const res = await fetch(`/api/posts/${id}/action`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ action: act })
            });
            const data = await res.json();
            if (data.success) {
                playSound("like");
                const span = btn.querySelector("span");
                if (act === "like" && span) span.textContent = data.likes;
                if (act === "favorite") {
                    if (span) span.textContent = data.favorites;
                    toggleFavoriteId(id);
                    showToast("Favoriler güncellendi! ⭐");
                }
                if (act === "save") {
                    if (span) span.textContent = data.saves;
                    toggleSavedId(id);
                    showToast("Kaydedilenler güncellendi! 🔖");
                }
            }
        }

        const cBtn = e.target.closest(".send-comment-btn");
        if (cBtn) {
            const id = cBtn.dataset.id;
            const box = document.getElementById(`comments-${id}`);
            const input = box?.querySelector(".comment-input");
            const text = input?.value.trim();
            if (!text) return;

            const res = await fetch(`/api/posts/${id}/comments`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text })
            });
            const data = await res.json();
            if (data.success) {
                playSound("msg");
                const div = document.createElement("div");
                div.className = "comment-item";
                div.innerHTML = `<strong class="clickable-username" data-username="${data.username}">@${data.username}:</strong> ${data.text}`;
                box.querySelector(".comments-list").appendChild(div);
                input.value = "";
            }
        }
    });

    // --- 6. GRUPLAR VE SOHBET (DB Sabitleme + DB Tepkiler + Okunmamış Sayacı + .TXT) ---
    let activeGroupId = null;
    let messageInterval = null;
    let lastMessagesHash = "";
    let typingTimeout = null;
    let currentMessagesCache = [];

    const READ_COUNTS_KEY = "simpletalk_group_read_counts";

    function getReadCounts() {
        try { return JSON.parse(localStorage.getItem(READ_COUNTS_KEY) || "{}"); }
        catch { return {}; }
    }

    function setGroupReadCount(groupId, count) {
        const all = getReadCounts();
        all[String(groupId)] = count;
        localStorage.setItem(READ_COUNTS_KEY, JSON.stringify(all));
    }

    function renderPinnedBar(pinnedText) {
        const bar = document.getElementById("pinned-message-bar");
        const txt = document.getElementById("pinned-message-text");
        if (!bar || !txt) return;
        if (pinnedText) {
            txt.textContent = `📌 ${pinnedText}`;
            bar.classList.remove("hidden");
        } else {
            txt.textContent = "";
            bar.classList.add("hidden");
        }
    }

    document.getElementById("unpin-message-btn")?.addEventListener("click", async () => {
        if (!activeGroupId) return;
        const res = await fetch(`/api/groups/${activeGroupId}/pin`, { method: "DELETE" });
        if (res.ok) {
            renderPinnedBar("");
            playSound("click");
            showToast("Sabitlenen mesaj kaldırıldı.");
        }
    });

    function startAutoRefresh(groupId) {
        stopAutoRefresh();
        lastMessagesHash = "";
        messageInterval = setInterval(() => {
            if (activeGroupId === groupId) {
                loadMessages(groupId, true);
                checkTypingStatus(groupId);
            }
        }, 2000);
    }

    function stopAutoRefresh() {
        if (messageInterval) {
            clearInterval(messageInterval);
            messageInterval = null;
        }
        const indicator = document.getElementById("typing-indicator");
        if (indicator) indicator.classList.add("hidden");
    }

    async function checkTypingStatus(groupId) {
        try {
            const res = await fetch(`/api/groups/${groupId}/typing`);
            if (!res.ok) return;
            const data = await res.json();
            const indicator = document.getElementById("typing-indicator");
            const others = (data.typing || []).filter(u => u !== currentUser);
            if (others.length > 0 && indicator) {
                indicator.textContent = `${others.join(", ")} yazıyor...`;
                indicator.classList.remove("hidden");
            } else if (indicator) {
                indicator.classList.add("hidden");
            }
        } catch {}
    }

    async function loadGroups() {
        const list = document.getElementById("groups-list");
        if (!list) return;
        renderSkeletons(list, 2);

        const res = await fetch("/api/groups");
        const groups = await res.json();
        list.innerHTML = "";

        const readCounts = getReadCounts();

        groups.forEach(g => {
            const card = document.createElement("div");
            card.className = "card glass";
            card.innerHTML = `
                <h4>${g.is_online ? "🟢" : "⚪"} ${g.name} <span class="unread-badge hidden" id="unread-badge-${g.id}">0</span></h4>
                <p class="muted small">Kurucu: ${g.creator} • ${g.member_count} üye</p>
                <p style="margin:8px 0;font-size:13px;">${g.description}</p>
                <button class="btn btn-primary join-group-btn" data-id="${g.id}" data-name="${g.name}" data-meta="Kurucu: ${g.creator}">
                    ${g.joined ? "Sohbeti Aç 💬" : "Katıl & Sohbet Et"}
                </button>
            `;
            list.appendChild(card);

            fetch(`/api/groups/${g.id}/messages`)
                .then(r => r.json())
                .then(payload => {
                    const msgs = Array.isArray(payload) ? payload : (payload.messages || []);
                    const lastSeen = Number(readCounts[String(g.id)] || 0);
                    const unread = Math.max(0, msgs.length - lastSeen);
                    const badge = document.getElementById(`unread-badge-${g.id}`);
                    if (badge && unread > 0 && String(activeGroupId) !== String(g.id)) {
                        badge.textContent = `${unread} yeni`;
                        badge.classList.remove("hidden");
                    }
                })
                .catch(() => {});
        });

        document.querySelectorAll(".join-group-btn").forEach(btn => {
            btn.addEventListener("click", async () => {
                playSound("click");
                activeGroupId = btn.dataset.id;
                await fetch(`/api/groups/${activeGroupId}/join`, { method: "POST" });
                document.getElementById("chat-group-name").textContent = btn.dataset.name;
                document.getElementById("chat-group-meta").textContent = btn.dataset.meta;
                document.getElementById("chat-box").classList.remove("hidden");
                document.getElementById("delete-group-btn").classList.remove("hidden");
                await loadMessages(activeGroupId, false);
                startAutoRefresh(activeGroupId);
            });
        });
    }

    document.getElementById("delete-group-btn")?.addEventListener("click", async () => {
        if (!activeGroupId) return;
        if (!confirm("Bu grubu ve tüm mesajlarını silmek istediğine emin misin?")) return;
        const res = await fetch(`/api/groups/${activeGroupId}`, { method: "DELETE" });
        if (res.ok) {
            playSound("delete");
            showToast("Grup silindi 🗑️");
            document.getElementById("chat-box")?.classList.add("hidden");
            stopAutoRefresh();
            activeGroupId = null;
            loadGroups();
        }
    });

    document.getElementById("create-group-btn")?.addEventListener("click", async () => {
        const name = document.getElementById("group-name")?.value.trim() || "";
        const creator = document.getElementById("group-creator")?.value.trim() || "";
        const description = document.getElementById("group-desc")?.value.trim() || "";

        const res = await fetch("/api/groups", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, creator, description })
        });
        const data = await res.json();
        if (data.success) {
            playSound("post");
            if (document.getElementById("group-name")) document.getElementById("group-name").value = "";
            if (document.getElementById("group-creator")) document.getElementById("group-creator").value = "";
            if (document.getElementById("group-desc")) document.getElementById("group-desc").value = "";
            showToast(`'${name}' grubu oluşturuldu!`);
            loadGroups();
        } else {
            showToast(data.message);
        }
    });

    function formatTime(isoStr) {
        if (!isoStr) {
            const d = new Date();
            return d.toTimeString().slice(0, 5);
        }
        const match = String(isoStr).match(/(\d{2}:\d{2})/);
        return match ? match[1] : String(isoStr).slice(0, 5);
    }

    async function loadMessages(groupId, isAuto = false) {
        const res = await fetch(`/api/groups/${groupId}/messages`);
        const payload = await res.json();
        const msgs = Array.isArray(payload) ? payload : (payload.messages || []);
        const pinnedMessage = Array.isArray(payload) ? "" : (payload.pinned_message || "");

        renderPinnedBar(pinnedMessage);
        currentMessagesCache = msgs;

        setGroupReadCount(groupId, msgs.length);
        const badge = document.getElementById(`unread-badge-${groupId}`);
        if (badge) badge.classList.add("hidden");

        const newHash = JSON.stringify(msgs.map(m => [m.id, m.content, m.reactions]));
        if (isAuto && newHash === lastMessagesHash) {
            return;
        }

        const hadPrevious = lastMessagesHash !== "" && newHash !== lastMessagesHash;
        lastMessagesHash = newHash;

        const box = document.getElementById("chat-messages");
        if (!box) return;
        box.innerHTML = "";
        msgs.forEach(m => {
            const isSelf = currentUser && m.username === currentUser;
            const div = document.createElement("div");
            div.className = isSelf ? "chat-msg self" : "chat-msg";

            let bodyHtml = "";
            let pinPreview = "";
            if (m.msg_type === "image" || m.msg_type === "gif") {
                bodyHtml = `<strong class="clickable-username" data-username="${m.username}">@${m.username}</strong><img src="${m.content}" alt="Medya">`;
                pinPreview = `@${m.username}: [Görsel / GIF]`;
            } else if (m.msg_type === "video") {
                bodyHtml = `<strong class="clickable-username" data-username="${m.username}">@${m.username}</strong><video src="${m.content}" controls></video>`;
                pinPreview = `@${m.username}: [Video]`;
            } else if (m.msg_type === "audio" || String(m.content || "").startsWith("data:audio/")) {
                bodyHtml = `<strong class="clickable-username" data-username="${m.username}">@${m.username}</strong><audio src="${m.content}" controls></audio>`;
                pinPreview = `@${m.username}: [Sesli Mesaj]`;
            } else {
                bodyHtml = `<strong class="clickable-username" data-username="${m.username}">@${m.username}:</strong> ${m.content}`;
                pinPreview = `@${m.username}: ${String(m.content || "").slice(0, 120)}`;
            }

            const reactions = m.reactions || {};
            const heartCount = Number(reactions["❤️"] || 0);
            const laughCount = Number(reactions["😂"] || 0);

            const safePin = pinPreview.replace(/"/g, "&quot;");
            const timeStr = formatTime(m.created_at);
            const editBtn = (isSelf && m.msg_type === "text")
                ? `<button class="msg-action-btn edit-msg-btn" data-id="${m.id}" data-text="${String(m.content || "").replace(/"/g, '&quot;')}" title="Düzenle">✏️</button>`
                : "";
            const delBtn = isSelf
                ? `<button class="msg-action-btn del-msg-btn" data-id="${m.id}" title="Sil">🗑️</button>`
                : "";

            div.innerHTML = `
                ${bodyHtml}
                <div class="msg-meta">
                    <span>${timeStr}</span>
                    <span class="msg-actions">
                        <button class="msg-action-btn pin-msg-btn" data-pin="${safePin}" title="Mesajı Sabitle">📌</button>
                        <button class="msg-action-btn react-msg-btn" data-id="${m.id}" data-emoji="❤️" title="Kalp">❤️${heartCount ? ` ${heartCount}` : ""}</button>
                        <button class="msg-action-btn react-msg-btn" data-id="${m.id}" data-emoji="😂" title="Gül">😂${laughCount ? ` ${laughCount}` : ""}</button>
                        ${editBtn}
                        ${delBtn}
                    </span>
                </div>
            `;
            box.appendChild(div);
        });
        box.scrollTop = box.scrollHeight;

        if (isAuto && hadPrevious) {
            playSound("msg");
        }
    }

    // Sohbeti .txt olarak indir
    document.getElementById("export-chat-btn")?.addEventListener("click", () => {
        if (!activeGroupId || !currentMessagesCache.length) {
            return showToast("İndirilecek mesaj bulunamadı.");
        }
        const gName = document.getElementById("chat-group-name")?.textContent || "SimpleTalk_Sohbet";
        const lines = currentMessagesCache.map(m => {
            const t = formatTime(m.created_at);
            let body = m.content || "";
            if (m.msg_type === "image" || m.msg_type === "gif") body = "[Görsel / GIF]";
            else if (m.msg_type === "video") body = "[Video]";
            else if (m.msg_type === "audio" || String(body).startsWith("data:audio/")) body = "[Sesli Mesaj]";
            return `[${t}] @${m.username}: ${body}`;
        });
        const content = `=== ${gName} ===\n\n${lines.join("\n")}\n`;
        const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${gName.replace(/[^a-zA-Z0-9_-]/g, "_")}_sohbet.txt`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        playSound("notif");
        showToast("Sohbet .txt olarak indirildi! 📥");
    });

    document.getElementById("chat-messages")?.addEventListener("click", async (e) => {
        const pinBtn = e.target.closest(".pin-msg-btn");
        if (pinBtn && activeGroupId) {
            const res = await fetch(`/api/groups/${activeGroupId}/pin`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ pinned_message: pinBtn.dataset.pin })
            });
            const data = await res.json();
            if (res.ok && data.success) {
                renderPinnedBar(data.pinned_message);
                playSound("notif");
                showToast("Mesaj sabitlendi! 📌");
            }
            return;
        }

        const delBtn = e.target.closest(".del-msg-btn");
        if (delBtn) {
            const msgId = delBtn.dataset.id;
            if (!confirm("Bu mesajı silmek istiyor musun?")) return;
            const res = await fetch(`/api/messages/${msgId}`, { method: "DELETE" });
            if (res.ok) {
                playSound("delete");
                showToast("Mesaj silindi");
                loadMessages(activeGroupId, false);
            }
            return;
        }

        const editBtn = e.target.closest(".edit-msg-btn");
        if (editBtn) {
            const msgId = editBtn.dataset.id;
            const newText = prompt("Mesajı düzenle:", editBtn.dataset.text);
            if (!newText || !newText.trim()) return;
            const res = await fetch(`/api/messages/${msgId}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ content: newText.trim() })
            });
            if (res.ok) {
                playSound("click");
                showToast("Mesaj düzenlendi ✏️");
                loadMessages(activeGroupId, false);
            }
            return;
        }

        const reactBtn = e.target.closest(".react-msg-btn");
        if (reactBtn && reactBtn.dataset.id) {
            const res = await fetch(`/api/messages/${reactBtn.dataset.id}/react`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ emoji: reactBtn.dataset.emoji })
            });
            const data = await res.json();
            if (res.ok && data.success) {
                reactBtn.textContent = `${reactBtn.dataset.emoji} ${data.count}`;
                playSound("like");
            }
        }
    });

    async function sendChatMessage() {
        if (!activeGroupId) return;
        const input = document.getElementById("chat-text-input");
        const content = input?.value.trim();
        if (!content) return;

        await fetch(`/api/groups/${activeGroupId}/messages`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content, msg_type: "text" })
        });
        playSound("msg");
        input.value = "";
        loadMessages(activeGroupId, false);
    }

    document.getElementById("send-chat-btn")?.addEventListener("click", sendChatMessage);

    const chatInput = document.getElementById("chat-text-input");
    chatInput?.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    });

    chatInput?.addEventListener("input", () => {
        if (!activeGroupId || !getSettings().typing) return;
        clearTimeout(typingTimeout);
        typingTimeout = setTimeout(() => {
            fetch(`/api/groups/${activeGroupId}/typing`, { method: "POST" }).catch(() => {});
        }, 300);
    });

    document.getElementById("chat-file-input")?.addEventListener("change", async (e) => {
        if (!activeGroupId || !e.target.files[0]) return;
        const fd = new FormData();
        fd.append("file", e.target.files[0]);
        await fetch(`/api/groups/${activeGroupId}/messages`, { method: "POST", body: fd });
        playSound("msg");
        e.target.value = "";
        loadMessages(activeGroupId, false);
    });

    document.getElementById("close-chat-btn")?.addEventListener("click", () => {
        document.getElementById("chat-box")?.classList.add("hidden");
        stopAutoRefresh();
        activeGroupId = null;
        renderPinnedBar("");
    });

    // --- GERÇEK SESLİ MESAJ (MediaRecorder -> Base64 Audio -> DB) ---
    const voiceBtn = document.getElementById("voice-record-btn");
    const voiceTimerEl = document.getElementById("voice-timer");
    let mediaRecorder = null;
    let audioChunks = [];
    let recordSeconds = 0;
    let recordTimerInterval = null;

    function formatRecTime(sec) {
        const m = String(Math.floor(sec / 60)).padStart(2, "0");
        const s = String(sec % 60).padStart(2, "0");
        return `${m}:${s}`;
    }

    function stopVoiceTimer() {
        if (recordTimerInterval) {
            clearInterval(recordTimerInterval);
            recordTimerInterval = null;
        }
        recordSeconds = 0;
        if (voiceTimerEl) {
            voiceTimerEl.textContent = "00:00";
            voiceTimerEl.classList.add("hidden");
        }
        voiceBtn?.classList.remove("voice-recording");
    }

    voiceBtn?.addEventListener("click", async () => {
        if (!activeGroupId) {
            return showToast("Önce bir grup sohbeti açmalısın.");
        }

        if (mediaRecorder && mediaRecorder.state === "recording") {
            mediaRecorder.stop();
            return;
        }

        if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
            return showToast("Bu tarayıcı sesli mesaj kaydını desteklemiyor.");
        }

        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            audioChunks = [];
            mediaRecorder = new MediaRecorder(stream);

            mediaRecorder.ondataavailable = (ev) => {
                if (ev.data && ev.data.size > 0) audioChunks.push(ev.data);
            };

            mediaRecorder.onstop = async () => {
                stream.getTracks().forEach(t => t.stop());
                stopVoiceTimer();

                const mimeType = mediaRecorder?.mimeType || "audio/webm";
                const blob = new Blob(audioChunks, { type: mimeType });
                audioChunks = [];
                if (blob.size < 200) return showToast("Kayıt çok kısa veya boştu.");

                const reader = new FileReader();
                reader.onloadend = async () => {
                    const base64Audio = reader.result;
                    if (!base64Audio || !activeGroupId) return;
                    await fetch(`/api/groups/${activeGroupId}/messages`, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ content: base64Audio, msg_type: "audio" })
                    });
                    playSound("msg");
                    showToast("Sesli mesaj gönderildi 🎙️");
                    loadMessages(activeGroupId, false);
                };
                reader.readAsDataURL(blob);
            };

            mediaRecorder.start();
            recordSeconds = 0;
            if (voiceTimerEl) {
                voiceTimerEl.textContent = "00:00";
                voiceTimerEl.classList.remove("hidden");
            }
            voiceBtn.classList.add("voice-recording");
            playSound("click");
            showToast("Kayıt başladı, göndermek için tekrar 🎙️'ye bas.");

            recordTimerInterval = setInterval(() => {
                recordSeconds += 1;
                if (voiceTimerEl) voiceTimerEl.textContent = formatRecTime(recordSeconds);
                if (recordSeconds >= 120 && mediaRecorder?.state === "recording") {
                    mediaRecorder.stop();
                }
            }, 1000);
        } catch {
            stopVoiceTimer();
            showToast("Mikrofon izni verilmedi veya erişilemedi.");
        }
    });

    // --- 6B. EMOJİ SEÇİCİ ---
    const emojiPicker = document.getElementById("emoji-picker");
    const emojiResults = document.getElementById("emoji-results");
    const emojiSearchInput = document.getElementById("emoji-search-input");
    let allEmojis = [];
    let emojisLoaded = false;

    async function loadAllEmojis() {
        if (emojisLoaded || !emojiResults) return;
        emojiResults.innerHTML = `<p class="muted small" style="grid-column: 1 / -1;">Emojiler yükleniyor...</p>`;
        try {
            const res = await fetch("/static/emojis.json");
            allEmojis = await res.json();
            emojisLoaded = true;
            renderEmojis(allEmojis);
        } catch {
            emojiResults.innerHTML = `<p class="muted small" style="grid-column: 1 / -1;">Emojiler yüklenemedi.</p>`;
        }
    }

    function renderEmojis(list) {
        if (!emojiResults) return;
        emojiResults.innerHTML = "";
        if (!list.length) {
            emojiResults.innerHTML = `<p class="muted small" style="grid-column: 1 / -1;">Sonuç bulunamadı.</p>`;
            return;
        }
        list.forEach(item => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "emoji-item";
            btn.textContent = item.char;
            btn.title = item.name || "";
            btn.style.fontSize = "22px";
            btn.style.padding = "4px";
            emojiResults.appendChild(btn);
        });
    }

    document.getElementById("emoji-toggle-btn")?.addEventListener("click", () => {
        playSound("click");
        emojiPicker?.classList.toggle("hidden");
        document.getElementById("gif-picker")?.classList.add("hidden");
        if (emojiPicker && !emojiPicker.classList.contains("hidden")) {
            loadAllEmojis();
            emojiSearchInput?.focus();
        }
    });

    document.getElementById("close-emoji-picker")?.addEventListener("click", () => {
        emojiPicker?.classList.add("hidden");
    });

    emojiSearchInput?.addEventListener("input", () => {
        const q = emojiSearchInput.value.trim().toLowerCase();
        if (!q) {
            renderEmojis(allEmojis);
            return;
        }
        const filtered = allEmojis.filter(item =>
            (item.name && item.name.toLowerCase().includes(q)) ||
            (item.category && item.category.toLowerCase().includes(q))
        );
        renderEmojis(filtered);
    });

    emojiResults?.addEventListener("click", (e) => {
        if (e.target.classList.contains("emoji-item") && chatInput) {
            chatInput.value += e.target.textContent;
            chatInput.focus();
            playSound("click");
        }
    });

    // --- 6C. SİTE İÇİ GIF ARAMA ---
    const gifPicker = document.getElementById("gif-picker");
    const gifResults = document.getElementById("gif-results");
    let gifOffset = 0;
    let currentGifQuery = "";
    const GIF_LIMIT = 50;

    const loadMoreGifsBtn = document.createElement("button");
    loadMoreGifsBtn.type = "button";
    loadMoreGifsBtn.className = "btn btn-outline btn-sm full-width hidden";
    loadMoreGifsBtn.style.marginTop = "8px";
    loadMoreGifsBtn.textContent = "Daha Fazla Göster (+50 GIF)";
    gifPicker?.appendChild(loadMoreGifsBtn);

    document.getElementById("gif-toggle-btn")?.addEventListener("click", () => {
        playSound("click");
        gifPicker?.classList.toggle("hidden");
        emojiPicker?.classList.add("hidden");
    });
    document.getElementById("close-gif-picker")?.addEventListener("click", () => {
        gifPicker?.classList.add("hidden");
    });

    async function searchGifs(isLoadMore = false) {
        if (!gifResults) return;
        if (!isLoadMore) {
            currentGifQuery = document.getElementById("gif-search-input")?.value.trim() || "funny";
            gifOffset = 0;
            gifResults.innerHTML = `<p class="muted small">GIF'ler aranıyor...</p>`;
            loadMoreGifsBtn.classList.add("hidden");
        } else {
            loadMoreGifsBtn.textContent = "Yükleniyor...";
            loadMoreGifsBtn.disabled = true;
        }

        try {
            const res = await fetch(`https://api.giphy.com/v1/gifs/search?api_key=v3myyw0ZRt9u1xfK0IMsK0NfkjHgWwqB&q=${encodeURIComponent(currentGifQuery)}&limit=${GIF_LIMIT}&offset=${gifOffset}&rating=pg-13`);
            const data = await res.json();

            if (!isLoadMore) {
                gifResults.innerHTML = "";
            }

            if (!data.data || data.data.length === 0) {
                if (!isLoadMore) {
                    gifResults.innerHTML = `<p class="muted small">Sonuç bulunamadı.</p>`;
                } else {
                    showToast("Başka GIF kalmadı.");
                }
                loadMoreGifsBtn.classList.add("hidden");
                return;
            }

            data.data.forEach(item => {
                const url = item.images?.fixed_height_small?.url || item.images?.original?.url;
                if (!url) return;
                const img = document.createElement("img");
                img.src = url;
                img.className = "gif-result-item";
                img.title = "Göndermek için tıkla";
                img.addEventListener("click", async () => {
                    if (!activeGroupId) return;
                    await fetch(`/api/groups/${activeGroupId}/messages`, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ content: url, msg_type: "gif" })
                    });
                    playSound("msg");
                    gifPicker?.classList.add("hidden");
                    loadMessages(activeGroupId, false);
                });
                gifResults.appendChild(img);
            });

            gifOffset += data.data.length;

            if (data.data.length === GIF_LIMIT) {
                loadMoreGifsBtn.classList.remove("hidden");
            } else {
                loadMoreGifsBtn.classList.add("hidden");
            }
        } catch {
            if (!isLoadMore) {
                gifResults.innerHTML = `<p class="muted small">GIF yüklenemedi. Dosya ekleme (📎) ile gönderebilirsin.</p>`;
            }
            loadMoreGifsBtn.classList.add("hidden");
        } finally {
            loadMoreGifsBtn.textContent = "Daha Fazla Göster (+50 GIF)";
            loadMoreGifsBtn.disabled = false;
        }
    }

    document.getElementById("gif-search-btn")?.addEventListener("click", () => searchGifs(false));
    document.getElementById("gif-search-input")?.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            e.preventDefault();
            searchGifs(false);
        }
    });
    loadMoreGifsBtn.addEventListener("click", () => searchGifs(true));

    // --- 7. BİLDİRİMLER & SEKME BAŞLIĞI SAYACI ---
    const notifDot = document.getElementById("notif-dot");

    async function refreshNotificationsBadge() {
        try {
            const res = await fetch("/api/notifications");
            const notifs = await res.json();
            const unreadCount = notifs.filter(n => !n.is_read).length;
            if (notifDot) {
                notifDot.classList.toggle("hidden", unreadCount === 0);
            }
            document.title = unreadCount > 0 ? `(${unreadCount}) ${BASE_TITLE}` : BASE_TITLE;
        } catch {}
    }

    async function renderNotificationsList() {
        const list = document.getElementById("notif-list");
        if (!list) return;
        const res = await fetch("/api/notifications");
        const notifs = await res.json();
        list.innerHTML = notifs.length
            ? notifs.map(n => `<div class="notif-item" style="${n.is_read ? "opacity:0.65;" : ""}">${n.message}</div>`).join("")
            : `<div class="muted small">Henüz bildirim yok.</div>`;
        await refreshNotificationsBadge();
    }

    document.getElementById("notif-btn")?.addEventListener("click", async () => {
        if (getSettings().notifSounds) playSound("notif");
        const panel = document.getElementById("notif-panel");
        panel?.classList.toggle("hidden");
        if (panel && !panel.classList.contains("hidden")) {
            await renderNotificationsList();
        }
    });

    document.getElementById("mark-all-read-btn")?.addEventListener("click", async () => {
        await fetch("/api/notifications/read-all", { method: "POST" });
        playSound("click");
        showToast("Tüm bildirimler okundu işaretlendi.");
        await renderNotificationsList();
    });

    document.getElementById("clear-notifs-btn")?.addEventListener("click", async () => {
        await fetch("/api/notifications", { method: "DELETE" });
        playSound("delete");
        showToast("Bildirimler temizlendi.");
        await renderNotificationsList();
    });

    setInterval(refreshNotificationsBadge, 4000);

    // --- 8. AYARLAR MENÜSÜ ---
    const defaultSettings = {
        sounds: true,
        notifSounds: true,
        animations: true,
        typing: true,
        theme: localStorage.getItem("simpletalk_theme") || "dark"
    };

    function getSettings() {
        try {
            return { ...defaultSettings, ...JSON.parse(localStorage.getItem("simpletalk_settings") || "{}") };
        } catch {
            return { ...defaultSettings };
        }
    }

    function applySettings(s) {
        soundEnabled = s.sounds;
        const soundToggle = document.getElementById("sound-toggle");
        if (soundToggle) soundToggle.textContent = s.sounds ? "🔊" : "🔇";
        htmlEl.setAttribute("data-theme", s.theme);
        if (themeBtn) themeBtn.textContent = s.theme === "dark" ? "🌙" : "☀️";
        document.body.style.scrollBehavior = s.animations ? "smooth" : "auto";
    }

    const settingsModal = document.getElementById("settings-modal");
    document.getElementById("settings-btn")?.addEventListener("click", () => {
        const s = getSettings();
        document.getElementById("setting-sounds").checked = s.sounds;
        document.getElementById("setting-notif-sounds").checked = s.notifSounds;
        document.getElementById("setting-animations").checked = s.animations;
        document.getElementById("setting-typing").checked = s.typing;
        document.getElementById("setting-theme").value = s.theme;
        settingsModal?.classList.remove("hidden");
        playSound("click");
    });

    document.getElementById("close-settings-modal")?.addEventListener("click", () => {
        settingsModal?.classList.add("hidden");
    });

    document.getElementById("save-settings-btn")?.addEventListener("click", () => {
        const s = {
            sounds: document.getElementById("setting-sounds").checked,
            notifSounds: document.getElementById("setting-notif-sounds").checked,
            animations: document.getElementById("setting-animations").checked,
            typing: document.getElementById("setting-typing").checked,
            theme: document.getElementById("setting-theme").value
        };
        localStorage.setItem("simpletalk_settings", JSON.stringify(s));
        localStorage.setItem("simpletalk_theme", s.theme);
        applySettings(s);
        settingsModal?.classList.add("hidden");
        showToast("Ayarlar kaydedildi ✅");
    });

    applySettings(getSettings());

    // --- 9. KAYDEDİLENLER & FAVORİLER (HESAP MENÜSÜ MODALLARI) ---
    const SAVED_KEY = "simpletalk_saved_ids";
    const FAVORITES_KEY = "simpletalk_favorite_ids";

    function getSavedIds() {
        try { return JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"); }
        catch { return []; }
    }

    function toggleSavedId(id) {
        const ids = getSavedIds();
        const strId = String(id);
        const idx = ids.indexOf(strId);
        if (idx === -1) ids.push(strId);
        else ids.splice(idx, 1);
        localStorage.setItem(SAVED_KEY, JSON.stringify(ids));
    }

    function getFavoriteIds() {
        try { return JSON.parse(localStorage.getItem(FAVORITES_KEY) || "[]"); }
        catch { return []; }
    }

    function toggleFavoriteId(id) {
        const ids = getFavoriteIds();
        const strId = String(id);
        const idx = ids.indexOf(strId);
        if (idx === -1) ids.push(strId);
        else ids.splice(idx, 1);
        localStorage.setItem(FAVORITES_KEY, JSON.stringify(ids));
    }

    async function renderCollectionModal(targetListId, idList, emptyMsg, kind) {
        const list = document.getElementById(targetListId);
        if (!list) return;
        list.innerHTML = `<div class="muted small">Yükleniyor...</div>`;
        if (!idList.length) {
            list.innerHTML = `<div class="muted small">${emptyMsg}</div>`;
            return;
        }
        const [pRes, sRes] = await Promise.all([
            fetch("/api/posts?type=post"),
            fetch("/api/posts?type=short")
        ]);
        const allItems = [...(await pRes.json()), ...(await sRes.json())];
        const matched = allItems.filter(item => idList.includes(String(item.id)));
        if (!matched.length) {
            list.innerHTML = `<div class="muted small">${emptyMsg}</div>`;
            return;
        }
        list.innerHTML = matched.map(p => `
            <div class="comment-item" style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
                <div>
                    <strong>@${p.username}</strong>
                    <div class="muted small">${p.content || "[Medya İçerik]"}</div>
                </div>
                <button type="button" class="btn btn-outline btn-sm remove-collection-btn" data-id="${p.id}" data-kind="${kind}">Kaldır</button>
            </div>
        `).join("");
    }

    const savedModal = document.getElementById("saved-modal");
    const favoritesModal = document.getElementById("favorites-modal");

    document.getElementById("open-saved-modal-btn")?.addEventListener("click", async () => {
        accountMenu?.classList.add("hidden");
        savedModal?.classList.remove("hidden");
        playSound("click");
        await renderCollectionModal("saved-modal-list", getSavedIds(), "Henüz kaydedilmiş içerik yok.", "saved");
    });

    document.getElementById("close-saved-modal")?.addEventListener("click", () => {
        savedModal?.classList.add("hidden");
    });

    document.getElementById("open-favorites-modal-btn")?.addEventListener("click", async () => {
        accountMenu?.classList.add("hidden");
        favoritesModal?.classList.remove("hidden");
        playSound("click");
        await renderCollectionModal("favorites-modal-list", getFavoriteIds(), "Henüz favori içerik yok.", "favorites");
    });

    document.getElementById("close-favorites-modal")?.addEventListener("click", () => {
        favoritesModal?.classList.add("hidden");
    });

    document.body.addEventListener("click", async (e) => {
        const remBtn = e.target.closest(".remove-collection-btn");
        if (!remBtn) return;
        const id = remBtn.dataset.id;
        const kind = remBtn.dataset.kind;
        if (kind === "saved") {
            toggleSavedId(id);
            await renderCollectionModal("saved-modal-list", getSavedIds(), "Henüz kaydedilmiş içerik yok.", "saved");
        } else {
            toggleFavoriteId(id);
            await renderCollectionModal("favorites-modal-list", getFavoriteIds(), "Henüz favori içerik yok.", "favorites");
        }
        playSound("delete");
    });

    // --- GELİŞTİRİCİ SEÇENEKLERİ ---
    const DEV_KEY = "simpletalk_dev_settings";
    const devModal = document.getElementById("dev-modal");

    function getDevSettings() {
        try { return { debugToasts: false, ...JSON.parse(localStorage.getItem(DEV_KEY) || "{}") }; }
        catch { return { debugToasts: false }; }
    }

    function openDevModal() {
        accountMenu?.classList.add("hidden");
        const ds = getDevSettings();
        const chk = document.getElementById("dev-debug-toasts");
        if (chk) chk.checked = Boolean(ds.debugToasts);
        const summary = document.getElementById("dev-session-summary");
        if (summary) {
            summary.textContent = `Kullanıcı: ${currentUser ? "@" + currentUser : "Misafir"} • Kaydedilen: ${getSavedIds().length} • Favori: ${getFavoriteIds().length}`;
        }
        devModal?.classList.remove("hidden");
        playSound("click");
    }

    document.getElementById("open-dev-modal-btn")?.addEventListener("click", openDevModal);
    document.getElementById("open-dev-modal-btn-guest")?.addEventListener("click", openDevModal);
    document.getElementById("close-dev-modal")?.addEventListener("click", () => devModal?.classList.add("hidden"));

    document.getElementById("dev-debug-toasts")?.addEventListener("change", (e) => {
        localStorage.setItem(DEV_KEY, JSON.stringify({ debugToasts: e.target.checked }));
    });

    document.getElementById("dev-clear-local-btn")?.addEventListener("click", () => {
        if (!confirm("Tarayıcıdaki yerel taslak, ayar ve liste verileri temizlensin mi?")) return;
        [DRAFT_KEY, STATUS_KEY, SAVED_KEY, FAVORITES_KEY, READ_COUNTS_KEY, "simpletalk_settings"].forEach(k => localStorage.removeItem(k));
        playSound("delete");
        showToast("Yerel veriler temizlendi.");
    });

    // --- 10. PAYLAŞIM MENÜSÜ ---
    const shareModal = document.getElementById("share-modal");
    const sharePreviewText = document.getElementById("share-preview-text");
    let currentShareUrl = window.location.href;
    let currentShareText = "SimpleTalk'ta bu içeriğe göz at!";

    function openShareModal(text, url) {
        currentShareText = text || "SimpleTalk'ta bu içeriğe göz at!";
        currentShareUrl = url || window.location.href;

        const fullMsg = `${currentShareText} ${currentShareUrl}`;
        const encText = encodeURIComponent(currentShareText);
        const encUrl = encodeURIComponent(currentShareUrl);
        const encFull = encodeURIComponent(fullMsg);

        if (sharePreviewText) sharePreviewText.textContent = currentShareText;
        document.getElementById("share-whatsapp").href = `https://wa.me/?text=${encFull}`;
        document.getElementById("share-x").href = `https://twitter.com/intent/tweet?text=${encText}&url=${encUrl}`;
        document.getElementById("share-telegram").href = `https://t.me/share/url?url=${encUrl}&text=${encText}`;
        document.getElementById("share-facebook").href = `https://www.facebook.com/sharer/sharer.php?u=${encUrl}`;

        shareModal?.classList.remove("hidden");
        playSound("click");
    }

    document.getElementById("close-share-modal")?.addEventListener("click", () => {
        shareModal?.classList.add("hidden");
    });

    document.getElementById("copy-share-link-btn")?.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(`${currentShareText} ${currentShareUrl}`);
            playSound("notif");
            showToast("Paylaşım linki kopyalandı! 🔗");
        } catch {
            showToast("Link kopyalanamadı.");
        }
    });

    document.getElementById("share-instagram-btn")?.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(`${currentShareText} ${currentShareUrl}`);
            showToast("Link kopyalandı! Instagram açılıyor 📸");
        } catch {}
        window.open("https://www.instagram.com/", "_blank", "noopener");
    });

    document.getElementById("share-account-btn")?.addEventListener("click", () => {
        accountMenu?.classList.add("hidden");
        const label = currentUser ? `SimpleTalk'ta @${currentUser} profilime göz at!` : "SimpleTalk'a katıl!";
        openShareModal(label, window.location.origin);
    });

    document.body.addEventListener("click", (e) => {
        const shareBtn = e.target.closest("[data-act='share']");
        if (shareBtn) {
            const card = shareBtn.closest("article");
            const author = card?.querySelector("strong")?.textContent || "SimpleTalk";
            const snippet = card?.querySelector("p")?.textContent?.slice(0, 80) || "";
            const url = `${window.location.origin}/#post-${shareBtn.dataset.id}`;
            openShareModal(`${author}: "${snippet}"`, url);
        }
    });

    // --- 11. VİDEO TAM EKRAN & GÖRSEL LIGHTBOX ---
    function toggleVideoFullscreen(video) {
        if (!video) return;
        if (document.fullscreenElement) {
            document.exitFullscreen?.();
        } else if (video.requestFullscreen) {
            video.requestFullscreen();
        } else if (video.webkitEnterFullscreen) {
            video.webkitEnterFullscreen();
        }
    }

    function enhanceVideos() {
        document.querySelectorAll("video.post-media-preview").forEach(video => {
            if (video.dataset.fsReady) return;
            video.dataset.fsReady = "1";

            video.addEventListener("dblclick", () => toggleVideoFullscreen(video));

            const fsBtn = document.createElement("button");
            fsBtn.type = "button";
            fsBtn.className = "btn btn-outline btn-sm";
            fsBtn.style.marginTop = "6px";
            fsBtn.textContent = "⛶ Tam Ekran";
            fsBtn.addEventListener("click", () => toggleVideoFullscreen(video));
            video.insertAdjacentElement("afterend", fsBtn);
        });
    }

    const videoObserver = new MutationObserver(() => enhanceVideos());
    videoObserver.observe(document.body, { childList: true, subtree: true });
    enhanceVideos();

    const lightboxModal = document.getElementById("lightbox-modal");
    const lightboxImg = document.getElementById("lightbox-img");

    document.body.addEventListener("click", (e) => {
        const img = e.target.closest("img.post-media-preview, .chat-msg img");
        if (img && img.src && lightboxModal && lightboxImg) {
            lightboxImg.src = img.src;
            lightboxModal.classList.remove("hidden");
            playSound("click");
        }
    });

    document.getElementById("close-lightbox-btn")?.addEventListener("click", () => {
        lightboxModal?.classList.add("hidden");
    });

    lightboxModal?.addEventListener("click", (e) => {
        if (e.target === lightboxModal) {
            lightboxModal.classList.add("hidden");
        }
    });

    // --- 12. GELİŞMİŞ MESAJLAŞMA (YANITLAMA & ARAMA) ---
    let replyToText = null;
    const replyPreview = document.getElementById("reply-preview");
    const replyPreviewText = document.getElementById("reply-preview-text");
    const chatSearchInput = document.getElementById("chat-search-input");

    document.getElementById("cancel-reply-btn")?.addEventListener("click", () => {
        replyToText = null;
        replyPreview?.classList.add("hidden");
    });

    function enhanceChatMessages() {
        document.querySelectorAll("#chat-messages .chat-msg").forEach(msgEl => {
            if (msgEl.dataset.faz3Ready) return;
            msgEl.dataset.faz3Ready = "1";

            const actions = msgEl.querySelector(".msg-actions");
            if (actions) {
                const replyBtn = document.createElement("button");
                replyBtn.type = "button";
                replyBtn.className = "msg-action-btn reply-msg-btn";
                replyBtn.title = "Yanıtla";
                replyBtn.textContent = "↩️";
                actions.prepend(replyBtn);
            }
        });
        applyChatSearchFilter();
    }

    function applyChatSearchFilter() {
        const q = chatSearchInput?.value.trim().toLowerCase() || "";
        document.querySelectorAll("#chat-messages .chat-msg").forEach(msgEl => {
            msgEl.style.display = (!q || msgEl.textContent.toLowerCase().includes(q)) ? "" : "none";
        });
    }

    chatSearchInput?.addEventListener("input", applyChatSearchFilter);

    document.getElementById("chat-messages")?.addEventListener("click", (e) => {
        const replyBtn = e.target.closest(".reply-msg-btn");
        if (replyBtn) {
            const msgEl = replyBtn.closest(".chat-msg");
            const fullText = msgEl?.childNodes[0]?.textContent?.trim() || msgEl?.querySelector("strong")?.textContent || "Mesaj";
            replyToText = fullText.slice(0, 60);
            if (replyPreviewText) replyPreviewText.textContent = `↩️ Yanıtlanan: ${replyToText}`;
            replyPreview?.classList.remove("hidden");
            chatInput?.focus();
            playSound("click");
        }
    });

    document.getElementById("send-chat-btn")?.addEventListener("click", () => {
        if (replyToText && chatInput?.value.trim()) {
            chatInput.value = `> "${replyToText}"\n${chatInput.value.trim()}`;
            replyToText = null;
            replyPreview?.classList.add("hidden");
        }
    }, true);

    chatInput?.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && replyToText && chatInput.value.trim()) {
            chatInput.value = `> "${replyToText}"\n${chatInput.value.trim()}`;
            replyToText = null;
            replyPreview?.classList.add("hidden");
        }
    }, true);

    document.getElementById("leave-group-btn")?.addEventListener("click", () => {
        if (!confirm("Bu gruptan ayrılmak istediğine emin misin?")) return;
        document.getElementById("chat-box")?.classList.add("hidden");
        stopAutoRefresh();
        activeGroupId = null;
        renderPinnedBar("");
        if (chatSearchInput) chatSearchInput.value = "";
        replyToText = null;
        replyPreview?.classList.add("hidden");
        playSound("delete");
        showToast("Gruptan ayrıldın.");
    });

    const chatBoxEl = document.getElementById("chat-messages");
    if (chatBoxEl) {
        const chatObserver = new MutationObserver((mutations) => {
            enhanceChatMessages();
            if (!getSettings().animations) return;
            mutations.forEach(m => {
                m.addedNodes.forEach(node => {
                    if (node.nodeType === 1 && node.classList?.contains("chat-msg")) {
                        node.classList.add("highlight-msg");
                        setTimeout(() => node.classList.remove("highlight-msg"), 900);
                    }
                });
            });
        });
        chatObserver.observe(chatBoxEl, { childList: true });
    }

    // --- 13. ANİMASYON & UÇUŞAN EFEKTLER ---
    function syncAnimationClass() {
        const s = getSettings();
        document.body.classList.toggle("no-animations", !s.animations);
    }
    syncAnimationClass();

    document.getElementById("save-settings-btn")?.addEventListener("click", () => {
        setTimeout(syncAnimationClass, 50);
    });

    function pulseButton(el) {
        if (!el || !getSettings().animations) return;
        el.classList.remove("pulse-once");
        void el.offsetWidth;
        el.classList.add("pulse-once");
        setTimeout(() => el.classList.remove("pulse-once"), 380);
    }

    function spawnFloatingHeart(x, y, emoji = "❤️") {
        if (!getSettings().animations) return;
        const el = document.createElement("span");
        el.className = "floating-heart";
        el.textContent = emoji;
        el.style.left = `${x}px`;
        el.style.top = `${y}px`;
        document.body.appendChild(el);
        setTimeout(() => el.remove(), 820);
    }

    document.body.addEventListener("click", (e) => {
        const likeBtn = e.target.closest("[data-act='like']");
        if (likeBtn) {
            pulseButton(likeBtn);
            const rect = likeBtn.getBoundingClientRect();
            spawnFloatingHeart(rect.left + rect.width / 2, rect.top, "❤️");
        }
        const favBtn = e.target.closest("[data-act='favorite']");
        if (favBtn) {
            pulseButton(favBtn);
            const rect = favBtn.getBoundingClientRect();
            spawnFloatingHeart(rect.left + rect.width / 2, rect.top, "⭐");
        }
        const saveBtn = e.target.closest("[data-act='save']");
        if (saveBtn) {
            pulseButton(saveBtn);
            const rect = saveBtn.getBoundingClientRect();
            spawnFloatingHeart(rect.left + rect.width / 2, rect.top, "🔖");
        }
        const reactBtn = e.target.closest(".react-msg-btn");
        if (reactBtn) {
            pulseButton(reactBtn);
            const rect = reactBtn.getBoundingClientRect();
            spawnFloatingHeart(rect.left + rect.width / 2, rect.top, reactBtn.dataset.emoji || "❤️");
        }
    });

    // --- 14. TASLAK & CANLI ARAMA / FİLTRE ---
    const DRAFT_KEY = "simpletalk_post_draft";
    const postInputEl = document.getElementById("post-input");
    if (postInputEl) {
        const savedDraft = localStorage.getItem(DRAFT_KEY);
        if (savedDraft && !postInputEl.value) postInputEl.value = savedDraft;
        postInputEl.addEventListener("input", () => {
            localStorage.setItem(DRAFT_KEY, postInputEl.value);
        });
    }

    const feedSearchInput = document.getElementById("feed-search-input");
    const feedFilterSelect = document.getElementById("feed-filter-select");

    function applyFeedSearchAndFilter() {
        const q = (feedSearchInput?.value || "").trim().toLowerCase();
        const mode = feedFilterSelect?.value || "all";

        document.querySelectorAll("#feed-list article.card").forEach(card => {
            const text = (card.textContent || "").toLowerCase();
            const hasVideo = Boolean(card.querySelector("video"));
            const hasImg = Boolean(card.querySelector("img.post-media-preview"));

            let modeMatch = true;
            if (mode === "video") modeMatch = hasVideo;
            if (mode === "media") modeMatch = hasImg;

            const textMatch = !q || text.includes(q);
            card.style.display = (textMatch && modeMatch) ? "" : "none";
        });
    }

    feedSearchInput?.addEventListener("input", applyFeedSearchAndFilter);
    feedFilterSelect?.addEventListener("change", applyFeedSearchAndFilter);

    // --- 15. KULLANICI ÖNİZLEME MODALI (DB BİYOGRAFİSİ DAHİL) & KLAVYE KISAYOLLARI ---
    const userPreviewModal = document.getElementById("user-preview-modal");
    let previewedUsername = "";

    async function openUserPreview(username) {
        if (!username || !userPreviewModal) return;
        previewedUsername = username;

        const handleEl = document.getElementById("preview-user-handle");
        const avatarEl = document.getElementById("preview-user-avatar");
        const bioEl = document.getElementById("preview-user-bio");
        const metaEl = document.getElementById("preview-user-meta");
        const postsStatEl = document.getElementById("preview-stat-posts");
        const commentsStatEl = document.getElementById("preview-stat-comments");

        if (handleEl) handleEl.textContent = `@${username}`;
        if (avatarEl) avatarEl.innerHTML = username.slice(0, 2).toUpperCase();
        if (bioEl) bioEl.textContent = "Yükleniyor...";
        if (metaEl) metaEl.textContent = username === currentUser ? "● Senin Profilin" : "SimpleTalk Üyesi";
        if (postsStatEl) postsStatEl.textContent = "0";
        if (commentsStatEl) commentsStatEl.textContent = "0";

        userPreviewModal.classList.remove("hidden");
        playSound("click");

        try {
            const res = await fetch(`/api/users/${encodeURIComponent(username)}`);
            const info = await res.json();
            if (res.ok && info.success) {
                if (bioEl) bioEl.textContent = info.bio || "Biyografi bilgisi bulunmuyor.";
                if (postsStatEl) postsStatEl.textContent = info.posts_count ?? 0;
                if (commentsStatEl) commentsStatEl.textContent = info.comments_count ?? 0;
                if (avatarEl && info.avatar) {
                    avatarEl.innerHTML = `<img src="${info.avatar}" alt="${username}">`;
                }
            } else if (bioEl) {
                bioEl.textContent = "Biyografi bilgisi bulunmuyor.";
            }
        } catch {
            if (bioEl) bioEl.textContent = "Biyografi bilgisi bulunmuyor.";
        }
    }

    document.getElementById("close-user-preview-modal")?.addEventListener("click", () => {
        userPreviewModal?.classList.add("hidden");
    });

    document.getElementById("preview-filter-posts-btn")?.addEventListener("click", () => {
        if (!previewedUsername) return;
        userPreviewModal?.classList.add("hidden");
        const feedTabBtn = document.querySelector('.nav-tab[data-tab="feed-tab"]');
        feedTabBtn?.click();
        if (feedSearchInput) {
            feedSearchInput.value = previewedUsername;
            applyFeedSearchAndFilter();
            feedSearchInput.focus();
        }
    });

    document.body.addEventListener("click", (e) => {
        const userEl = e.target.closest(".clickable-username");
        if (userEl?.dataset.username) {
            e.stopPropagation();
            openUserPreview(userEl.dataset.username);
        }
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            [
                authModal,
                profileModal,
                settingsModal,
                shareModal,
                userPreviewModal,
                accountInfoModal,
                savedModal,
                favoritesModal,
                devModal,
                lightboxModal
            ].forEach(m => m?.classList.add("hidden"));
            accountMenu?.classList.add("hidden");
            document.getElementById("notif-panel")?.classList.add("hidden");
            emojiPicker?.classList.add("hidden");
            gifPicker?.classList.add("hidden");
            return;
        }

        const tag = document.activeElement?.tagName;
        const isTypingField = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || document.activeElement?.isContentEditable;
        if (e.key === "/" && !isTypingField && !e.ctrlKey && !e.metaKey && !e.altKey) {
            const chatBoxVisible = !document.getElementById("chat-box")?.classList.contains("hidden");
            const feedTabVisible = !document.getElementById("feed-tab")?.classList.contains("hidden");
            if (chatBoxVisible && chatSearchInput) {
                e.preventDefault();
                chatSearchInput.focus();
            } else if (feedTabVisible && feedSearchInput) {
                e.preventDefault();
                feedSearchInput.focus();
            }
        }
    });

    // --- 16. YUKARI ÇIK BUTONU ---
    const scrollTopBtn = document.getElementById("scroll-top-btn");
    window.addEventListener("scroll", () => {
        if (!scrollTopBtn) return;
        scrollTopBtn.classList.toggle("hidden", window.scrollY < 260);
    });

    scrollTopBtn?.addEventListener("click", () => {
        window.scrollTo({ top: 0, behavior: getSettings().animations ? "smooth" : "auto" });
        playSound("click");
    });

    // --- Başlangıç ---
    checkMe();
    loadPosts("post");
    refreshNotificationsBadge();
});
