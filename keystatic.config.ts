import { config, collection, fields } from '@keystatic/core';

// The admin page at /keystatic. Locally it edits the files on disk; on the live site
// Jefrey signs in with GitHub and each save becomes a commit, which redeploys the site.
export default config({
  storage: import.meta.env.DEV
    ? { kind: 'local' }
    : { kind: 'github', repo: { owner: 'JefreyJurado', name: 'jefrey-jurado-portfolio' } },
  ui: {
    brand: { name: 'Jefrey Jurado — Portfolio' },
  },
  collections: {
    projects: collection({
      label: 'Projects',
      slugField: 'title',
      path: 'src/content/projects/*',
      format: { data: 'json' },
      columns: ['category', 'client'],
      schema: {
        title: fields.slug({
          name: { label: 'Title' },
          slug: { label: 'Web address', description: 'Used in the page link, e.g. /work/banana-thins/' },
        }),
        group: fields.select({
          label: 'Filter group',
          description: 'Which Work page filter this project appears under.',
          options: [
            { label: 'Packaging', value: 'packaging' },
            { label: 'Print', value: 'print' },
            { label: 'Branding', value: 'branding' },
            { label: 'Invitations', value: 'invitations' },
            { label: 'Social', value: 'social' },
          ],
          defaultValue: 'packaging',
        }),
        featured: fields.checkbox({
          label: 'Featured',
          description: 'Show in the Featured section at the top of the Work page.',
        }),
        order: fields.integer({
          label: 'Order',
          description: 'Lower numbers appear first. Featured projects always come before the rest.',
          defaultValue: 100,
        }),
        category: fields.text({ label: 'Category', description: 'Shown on the card, e.g. "Packaging · Amazon A+".' }),
        client: fields.text({ label: 'Client' }),
        year: fields.text({ label: 'Year', description: 'Optional, e.g. "2023" or "2021 – 2024".' }),
        summary: fields.text({ label: 'Summary', description: 'One sentence, shown under the title.', multiline: true }),
        cover: fields.image({
          label: 'Card cover (optional)',
          description: 'A 16:9 image for the Work page card. Leave empty to use the first A+ banner.',
          directory: 'src/assets/work',
          publicPath: '/src/assets/work/',
        }),
        products: fields.array(
          fields.object({
            name: fields.text({ label: 'Product name' }),
            format: fields.text({ label: 'Package format', description: 'e.g. "200g Clear Jar · 8 Servings"' }),
            highlights: fields.array(fields.text({ label: 'Highlight' }), {
              label: 'Highlights',
              itemLabel: (props) => props.value.slice(0, 60) || 'Highlight',
            }),
            specs: fields.array(
              fields.object({ label: fields.text({ label: 'Label' }), value: fields.text({ label: 'Value' }) }),
              { label: 'Specs', itemLabel: (props) => `${props.fields.label.value}: ${props.fields.value.value}` },
            ),
            modules: fields.array(
              fields.object({
                image: fields.image({
                  label: 'Image',
                  directory: 'src/assets/work',
                  publicPath: '/src/assets/work/',
                  validation: { isRequired: true },
                }),
                title: fields.text({ label: 'Title' }),
                subtitle: fields.text({ label: 'Subtitle' }),
                role: fields.text({ label: 'Role', description: 'e.g. "Shopper Hero · Usage Context"' }),
                dimensions: fields.text({ label: 'Dimensions', description: 'e.g. "970 × 600 px · 16:10"' }),
                stack: fields.checkbox({
                  label: 'Amazon A+ banner',
                  description: 'Shown in the 970px A+ stack, edge to edge, in this order.',
                }),
                craft: fields.select({
                  label: 'Kind of piece',
                  options: [
                    { label: 'Other', value: '' },
                    { label: 'Print die-line', value: 'dieline' },
                    { label: 'Studio / 3D render', value: 'studio' },
                    { label: 'Presentation sheet', value: 'composite' },
                  ],
                  defaultValue: '',
                }),
                pitch: fields.text({ label: 'Client pitch', multiline: true }),
                gloss: fields.text({
                  label: 'English gloss',
                  description: 'Social posts in Filipino only: one English line shown under the post.',
                  multiline: true,
                }),
                lang: fields.select({
                  label: 'Language of the post',
                  options: [
                    { label: 'English', value: '' },
                    { label: 'Filipino', value: 'tl' },
                  ],
                  defaultValue: '',
                }),
                alt: fields.text({
                  label: 'Image description',
                  description: 'One sentence saying what the image shows, read out to blind visitors and used by Google.',
                  multiline: true,
                }),
              }),
              { label: 'Images', itemLabel: (props) => props.fields.title.value || 'Image' },
            ),
          }),
          {
            label: 'Products',
            description: 'One product per case study (the page shows the first).',
            itemLabel: (props) => props.fields.name.value || 'Product',
          },
        ),
      },
    }),
  },
});
