// script.js
// Small JavaScript functions used throughout the application


// --------------------------------------------------
// 1. Confirmation before Issue / Return / Delete
// --------------------------------------------------

var confirmForms =
    document.querySelectorAll("form.confirm");

for (var i = 0; i < confirmForms.length; i++) {

    confirmForms[i].addEventListener(
        "submit",
        function (event) {

            var message =
                this.getAttribute("data-message")
                || "Are you sure?";

            if (!confirm(message)) {

                event.preventDefault();

            }

        }
    );
}


// --------------------------------------------------
// 2. Automatically hide alert messages
// --------------------------------------------------

setTimeout(
    function () {

        var alerts =
            document.querySelectorAll(".alert");

        for (var j = 0; j < alerts.length; j++) {

            alerts[j].style.display = "none";

        }

    },
    4000
);