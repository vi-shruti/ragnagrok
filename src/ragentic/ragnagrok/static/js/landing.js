// MODAL //

document.addEventListener('DOMContentLoaded', function () {
	const modal = document.getElementById('id_open_new_article_modal-dialog');
	const openBtn = document.getElementById('id_open_new_article_modal-item');
	const closeBtn = document.getElementById('id_open_new_article_modal-CloseBtn');

	openBtn.addEventListener('click', () => {
		modal.show();
	});

	closeBtn.addEventListener('click', () => {
		modal.close();
	});
});

document.addEventListener('DOMContentLoaded', function () {
	const smodal = document.getElementById('id_open_subject_modal-dialog');
	const openSBtn = document.getElementById('id_open_subject_modal-item');
	const closeSBtn = document.getElementById('id_open_subject_modal-CloseBtn');

	openSBtn.addEventListener('click', () => {
		smodal.show();
	});

	closeSBtn.addEventListener('click', () => {
		smodal.close();
	});
});
