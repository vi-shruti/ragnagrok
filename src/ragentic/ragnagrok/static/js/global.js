///////////////////////////////////////////////////////////////////////////////////////////////////////
////////////////////////////////////////// UTILITY FUNCTIONS //////////////////////////////////////////
///////////////////////////////////////////////////////////////////////////////////////////////////////

// Find CSRF token
function getCookie(name) {
	var cookieValue = null;
	if (document.cookie && document.cookie !== '') {
		var cookies = document.cookie.split(';');
		for (var i = 0; i < cookies.length; i++) {
			var cookie = jQuery.trim(cookies[i]);
			// Does this cookie string begin with the name we want?
			if (cookie.substring(0, name.length + 1) === (name + '=')) {
				cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
				break;
			}
		}
	}
	return cookieValue;
}
var csrftoken = getCookie('csrftoken');

/////////////////////////////////////////////////////////////////////////////////////////////////////////////
////////////////////////////////////////// GENERIC MATERIAL DESIGN //////////////////////////////////////////
/////////////////////////////////////////////////////////////////////////////////////////////////////////////

// function bindMaterialButtons() {
//     const forms = document.querySelectorAll('form');

//     forms.forEach(form => {
//         const buttons = form.querySelectorAll('md-outlined-button[type="submit"]');

//         buttons.forEach(button => {
//             button.addEventListener('click', function(event) {
//                 event.preventDefault();
//                 form.submit();
//             });
//         });
//     });
// }

// document.addEventListener('DOMContentLoaded', bindMaterialButtons);

// ACCORDIAN //

document.addEventListener('DOMContentLoaded', function () {
	const headers = document.querySelectorAll('.accordion-header');

	headers.forEach(header => {
		header.addEventListener('click', function () {
			const target = document.querySelector(this.dataset.target);

			// Toggle the current panel
			if (target.style.maxHeight) {
				target.style.maxHeight = null; // Collapse
			} else {
				// Collapse other panels
				document.querySelectorAll('.accordion-panel').forEach(panel => {
					panel.style.maxHeight = null;
				});

				// Expand the clicked panel
				target.style.maxHeight = target.scrollHeight + 'px';
			}
		});
	});
});


// DIALOG //

document.addEventListener('DOMContentLoaded', () => {
	// Utility to open a dialog no matter which API is available
	function openDialog(dlg) {
		if (!dlg) return;
		if (typeof dlg.show === 'function') {
			dlg.show();
		} else {
			dlg.open = true;
		}
	}

	// Utility to close a dialog
	function closeDialog(dlg) {
		if (!dlg) return;
		if (typeof dlg.close === 'function') {
			dlg.close();
		} else {
			dlg.open = false;
		}
	}

	// Open on button/menu click
	document.body.addEventListener('click', (event) => {
		const btn = event.target.closest(
			'md-filled-button, md-outlined-button, md-menu-item, md-icon-button'
		);
		if (!btn) return;

		const dialogId = btn.id.replace(/-item$/, '-dialog');
		const dlg = document.getElementById(dialogId);
		openDialog(dlg);
	});

	// Close on a “cancel”-type event or ESC (depends on the lib’s event name)
	document.querySelectorAll('md-dialog').forEach((dlg) => {
		// Some Material builds emit 'closed', some use 'close', some none at all.
		// Listen for whichever is present, but you can remove what you don’t need.
		dlg.addEventListener('close', () => closeDialog(dlg));
		dlg.addEventListener('closed', () => closeDialog(dlg));
		dlg.addEventListener('cancel', () => closeDialog(dlg)); // if your build emits this
	});
});

