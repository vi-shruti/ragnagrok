// md_field_states.js
export function applyFieldStates(root = document) {
  const fields = root.querySelectorAll('md-outlined-text-field, md-filled-text-field');

  fields.forEach(field => {
    const state = field.getAttribute('data-state');
    const message = field.getAttribute('data-message');

    // Remember whatever supporting-text was originally set in markup
    const originalSupporting = field.getAttribute('supporting-text');

    // Remove only *our* state classes/attrs
    field.classList.remove('state-error', 'state-success', 'state-warning', 'state-info', ); // 'success-icon'
    field.removeAttribute('error');
    field.removeAttribute('errorText');

    if (!state) {
      // If no custom state: keep the original helper text
      if (originalSupporting !== null) {
        field.setAttribute('supporting-text', originalSupporting);
      }
      return;
    }

    switch (state) {
      case 'error':
        field.setAttribute('error', '');
        if (message) field.setAttribute('errorText', message);
        field.classList.add('state-error');
        break;

      case 'success':
        field.setAttribute('supporting-text', message || originalSupporting || '');
        field.classList.add('state-success');
        break;

      case 'warning':
        field.setAttribute('supporting-text', message || originalSupporting || '');
        field.classList.add('state-warning');
        break;

      case 'info':
        field.setAttribute('supporting-text', message || originalSupporting || '');
        field.classList.add('state-info');
        break;
    }
  });
}

// run on load and after HTMX swaps
document.addEventListener('DOMContentLoaded', () => applyFieldStates());
document.body.addEventListener('htmx:afterSwap', () => applyFieldStates());

