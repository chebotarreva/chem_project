const apiUrl = '/api';
const pageSize = 10;
const spinner = '<i class="fas fa-spinner fa-spin"></i>';

let currentPage = 1;
let totalPages = 0;
let loadingMolecules = false;
let currentTaskId = null;
let statusTimer;

function escaped(value) {
    const span = document.createElement('span');
    span.textContent = value;
    return span.innerHTML;
}

function showMessage(id, message, type = 'info') {
    const element = document.getElementById(id);
    element.innerHTML = message ? `<div class="${type}">${message}</div>` : '';
    element.style.display = message ? 'block' : 'none';
}

async function request(path, options) {
    const response = await fetch(apiUrl + path, options);
    const data = await response.json();
    if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail) ? detail.map(item => item.msg).join(', ') : detail;
        throw new Error(message || `HTTP ${response.status}`);
    }
    return data;
}

function post(path, body) {
    return request(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
}

function showService(id, label, online, message) {
    const state = online ? 'online' : 'offline';
    document.getElementById(id).innerHTML = `${label}: <span class="${state}">${message}</span>`;
}

async function checkServices() {
    try {
        const data = await request('/health');
        const database = data.services.database === 'connected';
        const redis = data.services.redis === 'connected';
        showService('apiStatus', 'API', true, 'доступен');
        showService('dbStatus', 'база данных', database, database ? 'подключена' : 'недоступна');
        showService('redisStatus', 'Redis', redis, redis ? 'подключён' : 'недоступен');
    } catch {
        showService('apiStatus', 'API', false, 'недоступен');
        showService('dbStatus', 'база данных', false, 'статус неизвестен');
        showService('redisStatus', 'Redis', false, 'статус неизвестен');
    }
}

for (const button of document.querySelectorAll('.tab-link')) {
    button.addEventListener('click', () => {
        document.querySelector('.tab-link.active').classList.remove('active');
        document.querySelector('.tab-content.active').classList.remove('active');
        button.classList.add('active');
        document.getElementById(button.dataset.tab).classList.add('active');
        if (button.dataset.tab === 'list') loadMolecules();
    });
}

document.getElementById('addMoleculeForm').addEventListener('submit', async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const name = document.getElementById('name').value.trim();
    const smiles = document.getElementById('smiles').value.trim();
    if (!name || !smiles) {
        showMessage('addResult', 'заполни все поля', 'error');
        return;
    }

    showMessage('addResult', `${spinner} добавляем молекулу…`, 'loading');
    try {
        const molecule = await post('/molecules/', { name, smiles });
        showMessage('addResult', `
            <strong>молекула добавлена</strong><br>
            id: ${escaped(molecule.id)}<br>
            название: ${escaped(molecule.name)}<br>
            SMILES: <code>${escaped(molecule.smiles)}</code>
        `, 'success');
        form.reset();
    } catch (error) {
        showMessage('addResult', `ошибка: ${escaped(error.message)}`, 'error');
    }
});

function updatePagination() {
    const pages = Math.max(totalPages, 1);
    document.getElementById('pageInfo').textContent = `страница ${currentPage} из ${pages}`;
    document.getElementById('prevPage').disabled = loadingMolecules || currentPage <= 1;
    document.getElementById('nextPage').disabled = loadingMolecules || currentPage >= totalPages;
}

async function loadMolecules(page = currentPage) {
    if (loadingMolecules) return;
    loadingMolecules = true;
    updatePagination();
    const container = document.getElementById('moleculesList');
    container.innerHTML = `<p>${spinner} загружаем молекулы…</p>`;

    try {
        let data = await request(`/molecules/?page=${page}&page_size=${pageSize}`);
        const lastPage = Math.max(data.total_pages, 1);
        if (page > lastPage) {
            data = await request(`/molecules/?page=${lastPage}&page_size=${pageSize}`);
        }
        currentPage = data.page;
        totalPages = data.total_pages;

        container.replaceChildren();
        if (data.molecules.length === 0) {
            container.textContent = 'в базе пока нет молекул';
        }
        for (const molecule of data.molecules) {
            const card = document.createElement('div');
            card.className = 'molecule-card';
            card.innerHTML = `
                <h3>${escaped(molecule.name || 'без названия')}</h3>
                <p><strong>id:</strong> ${escaped(molecule.id)}</p>
                <p><strong>SMILES:</strong> <span class="smiles">${escaped(molecule.smiles)}</span></p>
                <button class="btn-secondary"><i class="fas fa-trash"></i> удалить</button>
            `;
            card.querySelector('button').addEventListener('click', () => deleteMolecule(molecule.id));
            container.appendChild(card);
        }
    } catch (error) {
        container.innerHTML = `<p class="error">ошибка загрузки: ${escaped(error.message)}</p>`;
    } finally {
        loadingMolecules = false;
        updatePagination();
    }
}

document.getElementById('prevPage').addEventListener('click', () => loadMolecules(currentPage - 1));
document.getElementById('nextPage').addEventListener('click', () => loadMolecules(currentPage + 1));
document.getElementById('loadMolecules').addEventListener('click', () => loadMolecules());

async function deleteMolecule(id) {
    if (!confirm(`удалить молекулу с id ${id}?`)) return;
    try {
        await request(`/molecules/${id}`, { method: 'DELETE' });
        await loadMolecules();
    } catch (error) {
        alert(`ошибка: ${error.message}`);
    }
}

function showSearchResults(id, data) {
    if (data.found_count === 0) {
        showMessage(id, 'ничего не нашлось', 'info');
        return;
    }
    const list = data.results.map(molecule => `
        <li>
            <strong>${escaped(molecule.name || 'без названия')}</strong>
            (id: ${escaped(molecule.id)})<br>
            <code class="smiles">${escaped(molecule.smiles)}</code>
        </li>
    `).join('');
    const cacheInfo = data.cached ? '<small>результат из кеша</small><br>' : '';
    showMessage(id, `
        ${cacheInfo}<strong>найдено молекул: ${escaped(data.found_count)}</strong>
        <ul class="search-results">${list}</ul>
    `, 'success');
}

document.getElementById('searchForm').addEventListener('submit', async event => {
    event.preventDefault();
    const substructure = document.getElementById('substructure').value.trim();
    if (!substructure) {
        showMessage('searchResult', 'введи SMILES субструктуры', 'error');
        return;
    }

    showMessage('searchResult', `${spinner} ищем субструктуру…`, 'loading');
    try {
        const data = await post('/search/', { substructure });
        showSearchResults('searchResult', data);
    } catch (error) {
        showMessage('searchResult', `ошибка: ${escaped(error.message)}`, 'error');
    }
});

document.getElementById('asyncSearchForm').addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.currentTarget.querySelector('button');
    clearTimeout(statusTimer);
    currentTaskId = null;
    showMessage('asyncTaskResult', '');

    const substructure = document.getElementById('asyncSubstructure').value.trim();
    if (!substructure) {
        showMessage('asyncTaskStatus', 'введи SMILES субструктуры', 'error');
        return;
    }

    button.disabled = true;
    showMessage('asyncTaskStatus', `${spinner} запускаем фоновую задачу…`, 'loading');
    try {
        const data = await post('/tasks/search/async', { substructure });
        currentTaskId = data.task_id;
        await checkTaskStatus(data.task_id);
    } catch (error) {
        showMessage('asyncTaskStatus', `ошибка: ${escaped(error.message)}`, 'error');
    } finally {
        button.disabled = false;
    }
});

async function checkTaskStatus(taskId) {
    const path = `/tasks/${encodeURIComponent(taskId)}`;
    try {
        const data = await request(`${path}/status`);
        if (taskId !== currentTaskId) return;

        if (data.status === 'SUCCESS') {
            const result = await request(`${path}/result`);
            if (taskId !== currentTaskId) return;
            showMessage('asyncTaskStatus', 'задача завершена', 'success');
            showSearchResults('asyncTaskResult', result.result);
        } else if (['FAILURE', 'REVOKED'].includes(data.status)) {
            showMessage('asyncTaskStatus', escaped(data.error || 'задача прервана'), 'error');
        } else {
            const message = escaped(data.message || 'задача в очереди или выполняется');
            const progress = data.total ? ` (${Math.round(100 * data.current / data.total)}%)` : '';
            showMessage('asyncTaskStatus', `${spinner} ${message}${progress}`, 'loading');
            statusTimer = setTimeout(() => checkTaskStatus(taskId), 2000);
        }
    } catch (error) {
        if (taskId === currentTaskId) {
            showMessage('asyncTaskStatus', `ошибка проверки задачи: ${escaped(error.message)}`, 'error');
        }
    }
}

checkServices();
setInterval(checkServices, 30000);
