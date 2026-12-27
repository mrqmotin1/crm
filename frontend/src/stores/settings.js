import { createDocumentResource } from 'frappe-ui'
import { hostBrand } from '@/utils/brand'
import { reactive, ref } from 'vue'

const settings = ref({})
const brand = reactive({ name: hostBrand().title, favicon: hostBrand().favicon })

const _settings = createDocumentResource({
  doctype: 'FCRM Settings',
  name: 'FCRM Settings',
  onSuccess: (data) => {
    settings.value = data
    getSettings().setupBrand()
    return data
  },
})

export function getSettings() {
  function setupBrand() {
    brand.name = settings.value?.brand_name || hostBrand().title
    brand.logo = settings.value?.brand_logo
    brand.favicon = settings.value?.favicon || hostBrand().favicon
  }

  return {
    _settings,
    settings,
    brand,
    setupBrand,
  }
}
