
// ParkSmart frontend interactions

document.addEventListener("DOMContentLoaded", () => {

    // Confirm before cancelling a booking
    const cancelForms = document.querySelectorAll(
        'form[action*="/cancel/"]'
    );

    cancelForms.forEach(form => {
        form.addEventListener("submit", (event) => {
            const confirmed = confirm(
                "Are you sure you want to cancel this booking?"
            );

            if (!confirmed) {
                event.preventDefault();
            }
        });
    });

    console.log("ParkSmart application loaded successfully!");
});
