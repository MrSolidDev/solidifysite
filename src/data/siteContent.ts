export type Service = {
  id: string
  icon: string
  title: string
  description: string
  deliverables: string[]
}

export const services: Service[] = [
  {
    id: 'software',
    icon: 'pi pi-desktop',
    title: 'Software a medida',
    description: 'Aplicaciones web que digitalizan procesos manuales y centralizan la información.',
    deliverables: ['Portales y sistemas internos', 'Dashboards operativos', 'APIs y backends'],
  },
  {
    id: 'integraciones',
    icon: 'pi pi-link',
    title: 'Integraciones y automatización',
    description: 'Conectamos sistemas y datos para reducir tareas repetitivas y errores.',
    deliverables: ['SAP y OData', 'Procesos financieros', 'SQL y APIs'],
  },
  {
    id: 'experiencias',
    icon: 'pi pi-sparkles',
    title: 'Experiencias interactivas',
    description: 'Contenido digital que responde a las personas en tiendas y espacios físicos.',
    deliverables: ['Digital signage', 'Interacción por sensores', 'Control de iluminación'],
  },
  {
    id: 'consultoria',
    icon: 'pi pi-compass',
    title: 'Consultoría técnica',
    description: 'Convertimos una necesidad de negocio en una ruta viable, con alcance y prioridades claras.',
    deliverables: ['Diagnóstico y arquitectura', 'Roadmap de producto', 'Acompañamiento técnico'],
  },
]

export const processSteps = [
  { number: '01', title: 'Entender', text: 'Identificamos el problema, las personas involucradas y el resultado que realmente importa.' },
  { number: '02', title: 'Diseñar', text: 'Definimos alcance, arquitectura y una experiencia coherente antes de construir.' },
  { number: '03', title: 'Construir', text: 'Entregamos por etapas visibles para validar temprano y reducir incertidumbre.' },
  { number: '04', title: 'Evolucionar', text: 'Medimos, documentamos y dejamos una base mantenible para el siguiente paso.' },
]
