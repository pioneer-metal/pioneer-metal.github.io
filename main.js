/** Shared behaviour for the static Pioneer Metal site. */
(() => {
    'use strict';
    const root = document.documentElement;
    const siteRoot = new URL('.', document.currentScript.src);
    const siteUrl = path => new URL(path, siteRoot).href;
    const staticLocale = root.dataset.siteLocale || 'en';
    const staticLocales = ['en', 'es', 'pt'];
    const legacyLocales = ['ru', 'ja', 'ko', 'ar', 'fr', 'sq', 'sr'];
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const assetRoot = 'https://raw.githubusercontent.com/pioneer-metal/pioneer-metal.github.io/refs/heads/main/resources/';
    const storage = {
        get(key) { try { return localStorage.getItem(key); } catch { return null; } },
        set(key, value) { try { localStorage.setItem(key, value); } catch { /* Preferences remain valid for this page. */ } }
    };

    const requestedLanguage = new URLSearchParams(location.search).get('lang');
    const savedLanguage = storage.get('preferred-lang');
    let currentLanguage = staticLocale === 'en' && !root.hasAttribute('data-static-only')
        ? [requestedLanguage, savedLanguage].find(lang => legacyLocales.includes(lang)) || 'en'
        : staticLocale;
    const profiles = {
        reinforcement: { image: 'Products_01.jpg', title: 'p1-name', description: 'p1-desc' },
        drywall: { image: 'Products_02.jpeg', title: 'p2-name', description: 'p2-desc' },
        custom: { image: 'Products_03.jpg', title: 'p3-name', description: 'p3-desc' }
    };
    let selectedProfile = 'reinforcement';
    const translate = key => (i18nData[currentLanguage] || i18nData.en)[key] || i18nData.en[key];
    const copy = translate;
    const setCopy = (element, copy) => {
        element.innerHTML = copy;
        // Legacy translations contain styling spans. The new system owns all presentation.
        element.querySelectorAll('span').forEach(span => span.replaceWith(...span.childNodes));
    };
    const bindImageFallback = image => {
        const fallbackImage = () => {
            const fallback = image.dataset.local;
            if (fallback && image.getAttribute('src') !== fallback) {
                image.closest('figure')?.querySelector('[data-cover-credit]')?.setAttribute('hidden', '');
                image.closest('picture')?.querySelectorAll('source').forEach(source => source.remove());
                if (image.dataset.fallbackAlt) image.alt = image.dataset.fallbackAlt;
                image.src = fallback;
            }
        };
        image.addEventListener('error', fallbackImage);
        if (image.complete && image.currentSrc && image.naturalWidth === 0) fallbackImage();
    };
    document.querySelectorAll('img[data-local]').forEach(bindImageFallback);

    function updateProfile(changeImage = true) {
        const selector = document.querySelector('[data-profile-selector]');
        if (!selector) return;
        const profile = profiles[selectedProfile];
        const image = selector.querySelector('.profile-preview');
        if (changeImage) {
            const requestedProfile = selectedProfile;
            const pending = new Image();
            const local = siteUrl(`resources/${profile.image}`);
            const original = assetRoot + profile.image;
            const optimized = siteUrl(`resources/optimized/${profile.image}.webp`);
            let candidate = optimized;
            pending.onload = () => {
                if (selectedProfile !== requestedProfile) return;
                image.getAnimations().forEach(animation => animation.cancel());
                image.dataset.local = local;
                const picture = image.closest('picture');
                if (picture && candidate === optimized) {
                    let source = picture.querySelector('source');
                    if (!source) {
                        source = document.createElement('source');
                        source.type = 'image/webp';
                        picture.prepend(source);
                    }
                    source.srcset = optimized;
                    image.src = original;
                } else {
                    picture?.querySelectorAll('source').forEach(source => source.remove());
                    image.src = pending.src;
                }
                updateProfile(false);
                if (!reduceMotion.matches) {
                    image.animate([{ opacity: .3 }, { opacity: 1 }], { duration: 450, easing: 'ease-out' });
                }
            };
            pending.onerror = () => {
                if (candidate === optimized) candidate = original;
                else if (candidate === original) candidate = local;
                else return;
                pending.src = candidate;
            };
            pending.src = candidate;
            return;
        }
        image.alt = translate(profile.title);
        selector.querySelector('.profile-photo-caption').textContent = translate(profile.title);
        const description = selector.querySelector('[data-profile-description]');
        description.dataset.i18n = profile.description;
        setCopy(description, translate(profile.description));
        const destination = selectedProfile === 'reinforcement'
            ? 'upvc-steel-reinforcement.html' : `products.html#${selectedProfile}`;
        const localePrefix = staticLocales.includes(staticLocale) && staticLocale !== 'en' ? `${staticLocale}/` : '';
        selector.querySelector('[data-profile-destination]').href = siteUrl(localePrefix + destination);
        selector.querySelectorAll('[data-profile]').forEach(option => {
            const active = option.dataset.profile === selectedProfile;
            option.classList.toggle('is-active', active);
            if (active) option.setAttribute('aria-current', 'true');
            else option.removeAttribute('aria-current');
        });
    }
    function setLanguage(language) {
        currentLanguage = i18nData[language] ? language : 'en';
        root.lang = currentLanguage;
        root.dir = currentLanguage === 'ar' ? 'rtl' : 'ltr';
        document.querySelectorAll('[data-i18n]').forEach(element => {
            const copy = translate(element.dataset.i18n);
            if (copy) setCopy(element, element.dataset.i18n === 'footer-company' ? copy.replace('{year}', new Date().getFullYear()) : copy);
        });
        const languageSelect = document.querySelector('#language');
        languageSelect.value = currentLanguage;
        languageSelect.setAttribute('aria-label', copy('language_label'));
        storage.set('preferred-lang', currentLanguage);
        updateProfile(false);
        updateThemeButton();
        updateMenuLabel();
        document.dispatchEvent(new Event('site:languagechange'));
    }
    function selectLanguage(language) {
        if (staticLocales.includes(language) && language !== staticLocale) {
            const alternate = document.querySelector(`link[rel="alternate"][hreflang="${language}"]`);
            if (alternate) {
                const target = new URL(new URL(alternate.href).pathname.slice(1), siteRoot);
                target.search = location.search;
                target.searchParams.delete('lang');
                target.hash = location.hash;
                storage.set('preferred-lang', language);
                location.assign(target.href);
                return;
            }
        }
        if (staticLocale !== 'en' && legacyLocales.includes(language)) {
            const alternate = document.querySelector('link[rel="alternate"][hreflang="en"]');
            const target = new URL(new URL(alternate.href).pathname.slice(1), siteRoot);
            target.search = location.search;
            target.searchParams.set('lang', language);
            target.hash = location.hash;
            storage.set('preferred-lang', language);
            location.assign(target.href);
            return;
        }
        setLanguage(language);
    }
    document.querySelector('#language')?.addEventListener('change', event => selectLanguage(event.target.value));
    document.querySelectorAll('.geo-languages a[hreflang]').forEach(link => {
        link.addEventListener('click', () => storage.set('preferred-lang', link.hreflang));
    });
    document.querySelectorAll('[data-profile]').forEach(option => {
        option.addEventListener('click', event => {
            if (!profiles[option.dataset.profile]) return;
            event.preventDefault();
            selectedProfile = option.dataset.profile;
            updateProfile();
        });
    });

    const themeSelect = document.querySelector('.theme-select');
    const deviceTheme = matchMedia('(prefers-color-scheme: dark)');
    const updateThemeButton = () => {
        const preference = storage.get('theme');
        const selected = preference === 'dark' || preference === 'light' ? preference : 'system';
        root.dataset.theme = selected === 'system' ? (deviceTheme.matches ? 'dark' : 'light') : selected;
        if (themeSelect) {
            themeSelect.value = selected;
            themeSelect.setAttribute('aria-label', copy('theme_label'));
        }
        document.querySelector('meta[name="theme-color"]')?.setAttribute('content', root.dataset.theme === 'dark' ? '#191d19' : '#f4f4f0');
    };
    themeSelect?.addEventListener('change', () => {
        if (themeSelect.value === 'system') {
            try { localStorage.removeItem('theme'); } catch { /* Device preference applies for this page. */ }
        } else storage.set('theme', themeSelect.value);
        updateThemeButton();
    });
    deviceTheme.addEventListener('change', updateThemeButton);
    updateThemeButton();

    const menuButton = document.querySelector('.menu-switch');
    const navigation = document.querySelector('#site-nav');
    const updateMenuLabel = () => {
        const open = navigation.classList.contains('is-open');
        const label = copy(open ? 'close' : 'menu');
        menuButton.querySelector('.menu-label').textContent = label;
        menuButton.setAttribute('aria-label', label);
        menuButton.querySelector('path').setAttribute('d', open ? 'M5 5l14 14M5 19L19 5' : 'M3 7h18M3 12h18M3 17h18');
    };
    const closeMenu = () => {
        navigation.classList.remove('is-open');
        menuButton.setAttribute('aria-expanded', 'false');
        updateMenuLabel();
    };
    menuButton?.addEventListener('click', () => {
        const open = navigation.classList.toggle('is-open');
        menuButton.setAttribute('aria-expanded', String(open));
        updateMenuLabel();
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && navigation.classList.contains('is-open')) {
            closeMenu();
            menuButton.focus();
        }
    });
    document.addEventListener('click', event => {
        if (!event.target.closest('.site-header')) closeMenu();
    });
    navigation.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
    window.matchMedia('(min-width: 901px)').addEventListener('change', closeMenu);

    const sectionSelector = document.querySelector('[data-section-selector]');
    if (sectionSelector) {
        let sectionTransition;
        const chooseSection = model => {
            sectionSelector.querySelectorAll('.section-model').forEach(panel => {
                panel.hidden = panel.id !== `section-${model}`;
            });
            sectionSelector.querySelectorAll('[data-section]').forEach(link => {
                const active = link.dataset.section === model;
                link.classList.toggle('is-active', active);
                if (active) link.setAttribute('aria-current', 'true');
                else link.removeAttribute('aria-current');
            });
        };
        sectionSelector.querySelectorAll('[data-section]').forEach(link => {
            link.addEventListener('click', event => {
                event.preventDefault();
                sectionTransition?.cancel();
                chooseSection(link.dataset.section);
                const panel = sectionSelector.querySelector(`#section-${link.dataset.section}`);
                if (panel && !reduceMotion.matches && panel.animate) {
                    sectionTransition = panel.animate([
                        { opacity: 0, transform: 'translateY(12px)' },
                        { opacity: 1, transform: 'translateY(0)' }
                    ], { duration: 350, easing: 'cubic-bezier(0.22,1,0.36,1)' });
                }
                history.replaceState(null, '', link.getAttribute('href'));
            });
        });
        const initialSection = location.hash.replace('#section-', '');
        chooseSection(['c', 'u', 'tube'].includes(initialSection) ? initialSection : 'c');
    }

    const form = document.querySelector('#contactForm');
    document.querySelectorAll('[data-inquiry]').forEach(link => {
        link.addEventListener('click', () => document.dispatchEvent(new CustomEvent('site:inquiry', {
            detail: { action: 'click', context: link.dataset.inquiry }
        })));
    });
    if (form) {
        const query = new URLSearchParams(location.search);
        const requestedProduct = query.get('product');
        if (requestedProduct) form.querySelector('#formProduct').value = requestedProduct;
        const requestedSection = query.get('section');
        if (['C', 'U', 'Tube'].includes(requestedSection)) form.querySelector('#formMsg').value = `Section: ${requestedSection}\nRequired dimensions:\nQuantity:\nDelivery destination:`;
        form.addEventListener('submit', event => {
            event.preventDefault();
            if (!form.reportValidity()) return;
            const name = form.querySelector('#formName').value.trim();
            const email = form.querySelector('#formEmail').value.trim();
            const product = form.querySelector('#formProduct').value;
            const message = form.querySelector('#formMsg').value.trim();
            const subject = query.get('subject') || `Pioneer Metal inquiry${product ? `: ${product}` : ''}`;
            const body = `Name: ${name}\nEmail: ${email}\nProduct: ${product || 'Not specified'}\n\n${message}`;
            document.dispatchEvent(new CustomEvent('site:inquiry', {
                detail: { action: 'email-draft', context: product || 'unspecified' }
            }));
            location.href = `mailto:pioneermetal@163.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
            form.querySelector('.form-status').textContent = copy('form_status');
        });
    }

    document.querySelectorAll('[data-copy-value]').forEach(button => {
        button.addEventListener('click', async () => {
            try {
                await navigator.clipboard.writeText(button.dataset.copyValue);
                button.textContent = copy('copied');
                window.setTimeout(() => { button.textContent = copy('copy'); }, 1800);
            } catch {
                const status = document.querySelector('.copy-status');
                if (status) status.textContent = button.dataset.copyValue;
            }
        });
    });

    setLanguage(currentLanguage);
    root.classList.add('enhanced');
    if ('IntersectionObserver' in window && !reduceMotion.matches) {
        const observer = new IntersectionObserver(entries => {
            entries.forEach(entry => {
                if (!entry.isIntersecting) return;
                const element = entry.target;
                const delay = Number(element.dataset.revealDelay || 0);
                element.animate([
                    { opacity: 0, transform: `translateY(${element.tagName === 'FIGURE' ? 32 : 20}px)` },
                    { opacity: 1, transform: 'translateY(0)' }
                ], { duration: 800, delay, easing: 'cubic-bezier(0.22,1,0.36,1)', fill: 'both' });
                observer.unobserve(element);
            });
        }, { threshold: .08 });
        document.querySelectorAll('[data-reveal]').forEach((element, index) => {
            element.dataset.revealDelay = String((index % 3) * 75);
            observer.observe(element);
        });
    }
})();
