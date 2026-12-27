// Hook `crm_brand` (crm/www/crm.py get_brand): the hosting app's name, icon and help link.
export function hostBrand() {
  return window.crm_brand || {}
}

export function applyBrand() {
  const { title, favicon, hide_docs } = hostBrand()
  if (title) document.title = title
  if (favicon) {
    document
      .querySelectorAll('link[rel="icon"], link[rel="apple-touch-icon"]')
      .forEach((link) => (link.href = favicon))
  }
  if (hide_docs) {
    const style = document.createElement('style')
    style.textContent = 'a[href^="https://docs.frappe.io"] { display: none !important; }'
    document.head.appendChild(style)
  }
}
