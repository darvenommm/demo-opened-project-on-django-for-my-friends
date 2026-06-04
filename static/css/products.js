document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector("#filter-form");
    if (!form) {
        return;
    }

    const search = form.querySelector('input[name="search"');

    let timer;

    if (search) {
        search.addEventListener("input", () => {
            clearTimeout(timer);
            timer = setTimeout(() => form.submit(), 400);
        });
    }

    form.querySelectorAll("select").forEach((selector) => void selector.addEventListener("change", () => form.submit()))
});
