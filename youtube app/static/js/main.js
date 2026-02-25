/* ViewTube main.js – UI interactions */

document.addEventListener('DOMContentLoaded', () => {

    // ---- Sidebar toggle ----
    const hamburgerBtn = document.getElementById('hamburgerBtn');
    const sidebar = document.getElementById('sidebar');
    const sidebarOverlay = document.getElementById('sidebarOverlay');
    const mainContent = document.getElementById('mainContent');

    function toggleSidebar() {
        sidebar.classList.toggle('open');
        sidebarOverlay.classList.toggle('open');
    }
    if (hamburgerBtn) hamburgerBtn.addEventListener('click', toggleSidebar);
    if (sidebarOverlay) sidebarOverlay.addEventListener('click', toggleSidebar);

    // ---- User dropdown ----
    const userMenuBtn = document.getElementById('userMenuBtn');
    const userDropdown = document.getElementById('userDropdown');
    if (userMenuBtn && userDropdown) {
        userMenuBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            userDropdown.classList.toggle('open');
        });
        document.addEventListener('click', () => userDropdown.classList.remove('open'));
    }

    // ---- Auto-dismiss flash alerts after 5s ----
    document.querySelectorAll('.alert').forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity .4s';
            setTimeout(() => alert.remove(), 400);
        }, 5000);
    });

    // ---- Search: clear button ----
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') searchInput.blur();
        });
    }

    // ---- Smooth sidebar scroll highlight ----
    const currentPath = window.location.pathname;
    document.querySelectorAll('.sidebar-link').forEach(link => {
        if (link.getAttribute('href') === currentPath) link.classList.add('active');
    });

    // ---- Lazy load image fallback ----
    document.querySelectorAll('img[loading="lazy"]').forEach(img => {
        img.addEventListener('error', () => {
            img.style.display = 'none';
            const placeholder = document.createElement('div');
            placeholder.className = img.classList.contains('thumbnail') ? 'thumbnail thumbnail-placeholder' : '';
            placeholder.innerHTML = '<i class="fas fa-image fa-2x" style="color:#444"></i>';
            img.parentNode.insertBefore(placeholder, img);
        });
    });

    // ---- Custom Video Player Logic ----
    const videoContainer = document.getElementById('videoContainer');
    const player = document.getElementById('mainPlayer');
    if (player && videoContainer) {
        const playPauseBtn = document.getElementById('playPauseBtn');
        const progressBarWatched = document.getElementById('progressBarWatched');
        const progressArea = document.getElementById('progressArea');
        const currentTimeEl = document.getElementById('currentTime');
        const durationTimeEl = document.getElementById('durationTime');
        const volumeSlider = document.getElementById('volumeSlider');
        const muteBtn = document.getElementById('muteBtn');
        const fullscreenBtn = document.getElementById('fullscreenBtn');
        const settingsBtn = document.getElementById('settingsBtn');
        const settingsMenu = document.getElementById('settingsMenu');

        // Play / Pause
        const togglePlay = () => {
            if (player.paused) {
                player.play();
                playPauseBtn.innerHTML = '<i class="fas fa-pause"></i>';
            } else {
                player.pause();
                playPauseBtn.innerHTML = '<i class="fas fa-play"></i>';
            }
        };
        playPauseBtn.addEventListener('click', togglePlay);
        player.addEventListener('click', togglePlay);

        // Update progress
        player.addEventListener('timeupdate', () => {
            const percent = (player.currentTime / player.duration) * 100;
            progressBarWatched.style.width = percent + '%';
            currentTimeEl.textContent = formatTime(player.currentTime);
        });

        player.addEventListener('loadedmetadata', () => {
            durationTimeEl.textContent = formatTime(player.duration);
        });

        // Seek
        progressArea.addEventListener('click', (e) => {
            const rect = progressArea.getBoundingClientRect();
            const pos = (e.pageX - rect.left) / rect.width;
            player.currentTime = pos * player.duration;
        });

        // Volume
        volumeSlider.addEventListener('input', (e) => {
            player.volume = e.target.value;
            player.muted = player.volume === 0;
            updateVolumeIcon();
        });

        muteBtn.addEventListener('click', () => {
            player.muted = !player.muted;
            updateVolumeIcon();
        });

        function updateVolumeIcon() {
            if (player.muted || player.volume === 0) {
                muteBtn.innerHTML = '<i class="fas fa-volume-mute"></i>';
            } else if (player.volume < 0.5) {
                muteBtn.innerHTML = '<i class="fas fa-volume-down"></i>';
            } else {
                muteBtn.innerHTML = '<i class="fas fa-volume-up"></i>';
            }
        }

        // Fullscreen
        fullscreenBtn.addEventListener('click', () => {
            if (!document.fullscreenElement) {
                videoContainer.requestFullscreen();
                fullscreenBtn.innerHTML = '<i class="fas fa-compress"></i>';
            } else {
                document.exitFullscreen();
                fullscreenBtn.innerHTML = '<i class="fas fa-expand"></i>';
            }
        });

        // Settings Menus
        const qualityOption = document.getElementById('qualityOption');
        const speedOption = document.getElementById('speedOption');
        const qualityMenu = document.getElementById('qualityMenu');
        const speedMenu = document.getElementById('speedMenu');

        settingsBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            settingsMenu.classList.toggle('open');
            qualityMenu.style.display = 'none';
            speedMenu.style.display = 'none';
        });

        qualityOption.addEventListener('click', (e) => {
            e.stopPropagation();
            settingsMenu.classList.remove('open');
            qualityMenu.style.display = 'flex';
        });

        speedOption.addEventListener('click', (e) => {
            e.stopPropagation();
            settingsMenu.classList.remove('open');
            speedMenu.style.display = 'flex';
        });

        document.getElementById('backToMainFromQuality').addEventListener('click', (e) => {
            e.stopPropagation();
            qualityMenu.style.display = 'none';
            settingsMenu.classList.add('open');
        });

        document.getElementById('backToMainFromSpeed').addEventListener('click', (e) => {
            e.stopPropagation();
            speedMenu.style.display = 'none';
            settingsMenu.classList.add('open');
        });

        // Speed Selection
        document.querySelectorAll('.speed-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.stopPropagation();
                const speed = item.dataset.speed;
                player.playbackRate = parseFloat(speed);

                document.querySelectorAll('.speed-item').forEach(el => el.classList.remove('active'));
                item.classList.add('active');

                document.querySelector('#speedOption .option-value').textContent = item.textContent;
                speedMenu.style.display = 'none';
                showToast(`Playback speed: ${item.textContent}`);
            });
        });

        // Quality Selection (Simulation)
        document.querySelectorAll('.quality-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.stopPropagation();
                const quality = item.dataset.quality;

                document.querySelectorAll('.quality-item').forEach(el => el.classList.remove('active'));
                item.classList.add('active');

                document.querySelector('#qualityOption .option-value').textContent = quality;
                qualityMenu.style.display = 'none';
                showToast(`Quality set to: ${quality}`);

                // In a real app, you would switch the <source src="..."> here
            });
        });

        document.addEventListener('click', () => {
            settingsMenu.classList.remove('open');
            qualityMenu.style.display = 'none';
            speedMenu.style.display = 'none';
        });

        function formatTime(seconds) {
            let m = Math.floor(seconds / 60);
            let s = Math.floor(seconds % 60);
            if (s < 10) s = '0' + s;
            return m + ':' + s;
        }

        // Storage and Shortcuts integration
        const storageKey = 'vt_pos_' + window.location.pathname;
        const saved = parseFloat(localStorage.getItem(storageKey));
        if (saved) player.currentTime = saved;
        player.addEventListener('timeupdate', () => {
            localStorage.setItem(storageKey, player.currentTime);
        });

        document.addEventListener('keydown', (e) => {
            if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) return;
            switch (e.key) {
                case ' ': case 'k': e.preventDefault(); togglePlay(); break;
                case 'ArrowRight': player.currentTime += 5; break;
                case 'ArrowLeft': player.currentTime -= 5; break;
                case 'ArrowUp':
                    e.preventDefault();
                    player.volume = Math.min(1, player.volume + 0.1);
                    volumeSlider.value = player.volume;
                    updateVolumeIcon();
                    break;
                case 'ArrowDown':
                    e.preventDefault();
                    player.volume = Math.max(0, player.volume - 0.1);
                    volumeSlider.value = player.volume;
                    updateVolumeIcon();
                    break;
                case 'f': fullscreenBtn.click(); break;
                case 'm': muteBtn.click(); break;
            }
        });
    }

    // ---- Data table sorting ----
    document.querySelectorAll('.data-table th[data-sort]').forEach(th => {
        th.style.cursor = 'pointer';
        th.addEventListener('click', () => {
            const table = th.closest('table');
            const tbody = table.querySelector('tbody');
            const col = Array.from(th.parentNode.children).indexOf(th);
            const asc = th.dataset.dir !== 'asc';
            th.dataset.dir = asc ? 'asc' : 'desc';
            const rows = Array.from(tbody.querySelectorAll('tr'));
            rows.sort((a, b) => {
                const av = a.cells[col]?.textContent.trim() || '';
                const bv = b.cells[col]?.textContent.trim() || '';
                const an = parseFloat(av.replace(/[^0-9.]/g, ''));
                const bn = parseFloat(bv.replace(/[^0-9.]/g, ''));
                if (!isNaN(an) && !isNaN(bn)) return asc ? an - bn : bn - an;
                return asc ? av.localeCompare(bv) : bv.localeCompare(av);
            });
            rows.forEach(r => tbody.appendChild(r));
        });
    });

    // ---- AI Generation Logic ----
    const aiGenUpload = document.getElementById('aiGenUpload');
    const aiGenEdit = document.getElementById('aiGenEdit');
    const titleInput = document.getElementById('title');
    const categoryInput = document.getElementById('category');
    const descInput = document.getElementById('description');

    async function handleAIGenerate(btn) {
        const title = titleInput.value.trim();
        const category = categoryInput ? categoryInput.value : '';

        if (!title) {
            showToast('Please enter a title first!', 3000);
            return;
        }

        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-robot fa-spin"></i> Generating...';
        btn.classList.add('ai-generating');

        try {
            const res = await fetch('/api/ai/generate-description', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF_TOKEN
                },
                body: JSON.stringify({ title, category })
            });

            const data = await res.json();
            if (data.description) {
                // Animate typing effect
                descInput.value = '';
                let i = 0;
                const speed = 20;
                function type() {
                    if (i < data.description.length) {
                        descInput.value += data.description.charAt(i);
                        i++;
                        setTimeout(type, speed);
                    }
                }
                type();
                showToast('AI Description Generated!', 2000);
            } else {
                showToast('AI error: ' + (data.error || 'Unknown error'), 3000);
            }
        } catch (e) {
            showToast('Failed to connect to AI service.', 3000);
        } finally {
            btn.disabled = false;
            btn.innerHTML = originalText;
            btn.classList.remove('ai-generating');
        }
    }

    if (aiGenUpload) aiGenUpload.addEventListener('click', () => handleAIGenerate(aiGenUpload));
    if (aiGenEdit) aiGenEdit.addEventListener('click', () => handleAIGenerate(aiGenEdit));

});

// ---- Global toast utility ----
function showToast(msg, duration = 2500) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();
    const t = document.createElement('div');
    t.className = 'toast';
    t.textContent = msg;
    document.body.appendChild(t);
    requestAnimationFrame(() => {
        requestAnimationFrame(() => t.classList.add('show'));
    });
    setTimeout(() => {
        t.classList.remove('show');
        setTimeout(() => t.remove(), 300);
    }, duration);
}
