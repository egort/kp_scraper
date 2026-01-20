const translations = {
    original: {
        kinds: 'Виды',
        types: 'Типы',
        allKinds: 'Все виды',
        allTypes: 'Все типы',
        searchPlaceholder: 'Поиск товаров...',
        perPage: 'на стр.',
        newest: 'Новые объявления',
        priceAsc: 'Сначала дешевые',
        priceDesc: 'Сначала дорогие',
        refresh: 'Обновити',
        back: 'Назад',
        forward: 'Вперед',
        page: 'Стр.',
        loading: 'Загрузка...',
        noResults: 'Нема резултата',
        showing: 'Приказано'
    },
    ru: {
        kinds: 'Категории',
        types: 'Подкатегории',
        allKinds: 'Все категории',
        allTypes: 'Все подкатегории',
        searchPlaceholder: 'Поиск товаров...',
        perPage: 'на стр.',
        newest: 'Новые объявления',
        priceAsc: 'Сначала дешевые',
        priceDesc: 'Сначала дорогие',
        refresh: 'Обновить',
        back: 'Назад',
        forward: 'Вперед',
        page: 'Стр.',
        loading: 'Загрузка...',
        noResults: 'Нет результатов',
        showing: 'Показано'
    },
    en: {
        kinds: 'Categories',
        types: 'Subcategories',
        allKinds: 'All categories',
        allTypes: 'All subcategories',
        searchPlaceholder: 'Search products...',
        perPage: 'per page',
        newest: 'Newest ads',
        priceAsc: 'Price: Low to High',
        priceDesc: 'Price: High to Low',
        refresh: 'Refresh',
        back: 'Back',
        forward: 'Forward',
        page: 'Page',
        loading: 'Loading...',
        noResults: 'No results',
        showing: 'Showing'
    }
};

const state = {
    page: 1,
    limit: parseInt(localStorage.getItem('limit')) || 20,
    search: '',
    category: '',
    mainCategory: '',
    subCategory: '',
    lang: 'original',
    sortBy: 'date_desc',
    totalPages: 1
};

const elements = {
    grid: document.getElementById('adsGrid'),
    mainCategories: document.getElementById('mainCategorySelect'),
    subCategories: document.getElementById('subCategorySelect'),
    search: document.getElementById('searchInput'),
    lang: document.getElementById('langSelect'),
    limit: document.getElementById('limitSelect'),
    sort: document.getElementById('sortSelect'),
    prev: document.getElementById('prevPage'),
    next: document.getElementById('nextPage'),
    info: document.getElementById('pageInfo'),
    refresh: document.getElementById('refreshBtn')
};

// --- API ---

function updateUILanguage() {
    const t = translations[state.lang];
    
    // Update sidebar
    document.querySelector('.filter-section h3:first-of-type').textContent = t.kinds;
    document.querySelector('.filter-section h3:last-of-type').textContent = t.types;
    
    // Update selects
    elements.mainCategories.options[0].text = t.allKinds;
    elements.subCategories.options[0].text = t.allTypes;
    elements.search.placeholder = t.searchPlaceholder;
    
    // Update limit select
    Array.from(elements.limit.options).forEach(opt => {
        opt.text = opt.value + ' ' + t.perPage;
    });
    
    // Update sort select
    elements.sort.options[0].text = t.newest;
    elements.sort.options[1].text = t.priceAsc;
    elements.sort.options[2].text = t.priceDesc;
    
    // Update buttons
    document.querySelector('#refreshBtn').innerHTML = '<span id="refreshIcon">↻</span> ' + t.refresh;
    elements.prev.textContent = '← ' + t.back;
    elements.next.textContent = t.forward + ' →';
}

async function fetchAds() {
    const t = translations[state.lang];
    elements.grid.innerHTML = `<div style="color:var(--text-secondary); text-align:center; grid-column: 1/-1;">${t.loading}</div>`;

    try {
        const params = new URLSearchParams({
            page: state.page,
            limit: state.limit,
            sort_by: state.sortBy,
            lang: state.lang
        });

        if (state.search) params.append('q', state.search);
        if (state.category && state.category !== 'All') params.append('category', state.category);
        if (state.mainCategory) params.append('main_category', state.mainCategory);
        if (state.subCategory) params.append('sub_category', state.subCategory);

        const res = await fetch(`/api/ads?${params}`);
        const data = await res.json();

        state.totalPages = data.pages;
        renderAds(data.data);
        updatePagination(data.page, data.pages, data.total);
    } catch (e) {
        console.error(e);
        const t = translations[state.lang];
        elements.grid.innerHTML = `<div style="color:red; text-align:center; grid-column: 1/-1;">${t.noResults}</div>`;
    }
}

async function fetchCategories() {
    try {
        const res = await fetch('/api/categories');
        const data = await res.json();
        renderCategories(data);
    } catch (e) {
        console.error(e);
    }
}

async function fetchMainCategories() {
    try {
        const res = await fetch(`/api/main_categories?lang=${state.lang}`);
        const data = await res.json();
        renderMainCategories(data);
    } catch (e) {
        console.error('Failed to load main categories', e);
    }
}

async function fetchSubCategories() {
    try {
        const params = new URLSearchParams({ lang: state.lang });
        if (state.mainCategory) params.append('main_category', state.mainCategory);
        const res = await fetch(`/api/sub_categories?${params}`);
        const data = await res.json();
        renderSubCategories(data);
    } catch (e) {
        console.error('Failed to load sub categories', e);
    }
}

async function triggerScrape() {
    if (!confirm('Запустить процесс обновления данных? Это может занять несколько минут.')) return;

    try {
        const res = await fetch('/api/scrape', { method: 'POST' });
        const data = await res.json();
        alert('Скрапинг запущен! Данные обновятся автоматически по завершении (пока нет авто-обновления UI, обновите страницу позже).');
    } catch (e) {
        alert('Ошибка при запуске');
    }
}

// --- Render ---

function renderAds(ads) {
    elements.grid.innerHTML = '';

    if (ads.length === 0) {
        elements.grid.innerHTML = '<div style="color:var(--text-secondary); text-align:center; grid-column: 1/-1;">Ничего не найдено</div>';
        return;
    }

    ads.forEach(ad => {
        const card = document.createElement('div');
        card.className = 'ad-card';
        
        const displayCategory = ad.display_main_category || ad.main_category || ad.category;
        const displaySubCategory = ad.display_sub_category || ad.sub_category;
        const categoryText = displaySubCategory ? `${displayCategory} / ${displaySubCategory}` : displayCategory;
        
        card.innerHTML = `
            <a href="${ad.url}" target="_blank" class="ad-image-container">
                <img src="${ad.image_url || 'https://via.placeholder.com/300x200?text=No+Image'}" alt="${ad.title}" class="ad-image">
            </a>
            <div class="ad-content">
                <a href="${ad.url}" target="_blank" class="ad-title" title="${ad.display_title || ad.title}">${ad.display_title || ad.title}</a>
                <div class="ad-footer">
                    <div class="ad-price">${ad.price_raw}</div>
                </div>
            </div>
        `;
        elements.grid.appendChild(card);
    });
}

function renderMainCategories(categories) {
    const t = translations[state.lang];
    elements.mainCategories.innerHTML = `<option value="">${t.allKinds}</option>`;
    categories.forEach(cat => {
        const option = document.createElement('option');
        option.value = cat.original || cat.name;
        option.textContent = `${cat.name} (${cat.count})`;
        elements.mainCategories.appendChild(option);
    });
}

function renderSubCategories(categories) {
    const t = translations[state.lang];
    elements.subCategories.innerHTML = `<option value="">${t.allTypes}</option>`;
    categories.forEach(cat => {
        const option = document.createElement('option');
        option.value = cat.original || cat.name;
        option.textContent = `${cat.name} (${cat.count})`;
        elements.subCategories.appendChild(option);
    });
}

function updatePagination(current, total, totalCount) {
    const t = translations[state.lang];
    elements.info.textContent = `${t.page} ${current} из ${total} (${t.showing}: ${totalCount})`;
    elements.prev.disabled = current <= 1;
    elements.next.disabled = current >= total;
}

// --- Actions ---

function setMainCategory(cat) {
    state.mainCategory = cat;
    state.subCategory = ''; // reset sub
    state.page = 1;
    fetchSubCategories(); // reload subs
    fetchAds();
}

function setSubCategory(cat) {
    state.subCategory = cat;
    state.page = 1;
    fetchAds();
}

function setLang(lang) {
    state.lang = lang;
    state.page = 1;
    fetchAds();
}

function setLimit(limit) {
    state.limit = parseInt(limit);
    localStorage.setItem('limit', limit);
    state.page = 1;
    fetchAds();
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// --- Listeners ---

elements.search.addEventListener('input', debounce((e) => {
    state.search = e.target.value;
    state.page = 1;
    fetchAds();
}, 300));

elements.sort.addEventListener('change', (e) => {
    state.sortBy = e.target.value;
    state.page = 1;
    fetchAds();
});

elements.mainCategories.addEventListener('change', (e) => setMainCategory(e.target.value));
elements.subCategories.addEventListener('change', (e) => setSubCategory(e.target.value));
elements.lang.addEventListener('change', (e) => setLang(e.target.value));
elements.limit.addEventListener('change', (e) => setLimit(e.target.value));

function setLang(lang) {
    state.lang = lang;
    state.page = 1;
    updateUILanguage();
    fetchMainCategories();
    fetchSubCategories();
    fetchAds();
}

elements.prev.addEventListener('click', () => {
    if (state.page > 1) {
        state.page--;
        fetchAds();
    }
});

elements.next.addEventListener('click', () => {
    if (state.page < state.totalPages) {
        state.page++;
        fetchAds();
    }
});

elements.refresh.addEventListener('click', triggerScrape);

// --- Init ---
elements.limit.value = state.limit;
updateUILanguage();
fetchMainCategories();
fetchSubCategories();
fetchAds();
