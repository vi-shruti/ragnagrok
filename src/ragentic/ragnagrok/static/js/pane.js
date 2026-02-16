document.addEventListener('DOMContentLoaded', function () {
    const leftPane = document.getElementById('leftPane');
    const rightPane = document.getElementById('rightPane');
    const resizer = document.getElementById('resizer');

    let isResizing = false;

    if (resizer) {
        resizer.addEventListener('mousedown', function (e) {
            isResizing = true;
            document.addEventListener('mousemove', resize);
            document.addEventListener('mouseup', stopResize);
        });

        function resize(e) {
            if (isResizing) {
                leftPane.style.width = e.clientX + 'px';
            }
        }

        function stopResize() {
            isResizing = false;
            document.removeEventListener('mousemove', resize);
        }

        // listItems.forEach(item => {
        //     item.addEventListener('click', function () {
        //         const itemId = this.getAttribute('data-id');
        //         // Fetch item details from server
        //         fetch(`/api/item/${itemId}/`)
        //             .then(response => response.json())
        //             .then(data => {
        //                 document.getElementById('itemDetails').innerHTML = `
        //           <h3>${data.title}</h3>
        //           <p>${data.description}</p>
        //         `;
        //                 if (window.innerWidth <= 768) {
        //                     rightPane.classList.add('open');
        //                 }
        //             });
        //     });
        // });

        // Close detail pane on small screens
        rightPane.addEventListener('click', function (e) {
            if (window.innerWidth <= 768 && e.target === this) {
                this.classList.remove('open');
            }
        });
    };
});


////////////////////////////////////////////////////////////////////////////////////////////////
//////////////////////////////////////////// PANE //////////////////////////////////////////////
////////////////////////////////////////////////////////////////////////////////////////////////
// const listItems = document.querySelectorAll('.list-item');
// document.addEventListener('DOMContentLoaded', function () {
//     const listItems = document.querySelectorAll('.list-item');
//     const detailsPane = document.getElementById('item-details');

//     listItems.forEach(item => {
//         item.addEventListener('click', function () {
//             const itemId = this.getAttribute('data-id');
//             // Fetch item details from server
//             fetch(`/api/item/${itemId}/`)
//                 .then(response => response.json())
//                 .then(data => {
//                     detailsPane.innerHTML = `
//                     <h3 class="typography-headline-small">${data.title}</h3>
//                     <p class="typography-body-medium">${data.description}</p>
//                     `;
//                 });
//         });
//     });
// });
