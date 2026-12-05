import type { ImageMetadata } from 'astro';
import path from 'node:path';
import sharp from 'sharp';

// One JSON file per case study in src/content/projects/ (made by scripts/import-materials.py, editable at /keystatic),
// with its images in src/assets/work/<slug>/. A case holds one or more products (the coffee line has six); each
// product is a set of modules: Amazon A+ banners ("stack"), print die-lines, studio renders and a presentation sheet.
const entries = import.meta.glob<ProjectEntry>('/src/content/projects/*.json', { eager: true, import: 'default' });
const files = import.meta.glob<{ default: ImageMetadata }>(
  '/src/assets/work/**/*.{jpg,jpeg,png,webp,JPG,JPEG,PNG}',
  { eager: true },
);

export interface WorkImage {
  img: ImageMetadata;
  caption: string;
  // Describes the image for screen readers and search engines.
  alt: string;
  // Soft background colour sampled from the image itself, used behind it on the site.
  tint: string;
}

const NEUTRAL_TINT = 'hsl(40 6% 94%)';

// Averages the image's colourful pixels (ignoring white paper, black and greys)
// and returns that hue as a light pastel, so each design sits on a background that matches it.
async function tintOf(globKey: string): Promise<string> {
  const { data, info } = await sharp(path.join(process.cwd(), globKey))
    .resize(48, 48, { fit: 'inside' })
    .removeAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });

  let r = 0, g = 0, b = 0, weight = 0;
  for (let i = 0; i < data.length; i += info.channels) {
    const [R, G, B] = [data[i], data[i + 1], data[i + 2]];
    const max = Math.max(R, G, B);
    const sat = max === 0 ? 0 : (max - Math.min(R, G, B)) / max;
    if (max < 30 || sat < 0.18) continue;
    r += R * sat; g += G * sat; b += B * sat; weight += sat;
  }
  if (weight < 20) return NEUTRAL_TINT;

  const [h, s] = rgbToHsl(r / weight, g / weight, b / weight);
  // Averaging mutes colours, so lift the saturation back into a clear but soft pastel range.
  const sat = Math.min(Math.max(s * 1.5, 0.3), 0.62);
  return `hsl(${Math.round(h)} ${Math.round(sat * 100)}% 90%)`;
}

function rgbToHsl(r: number, g: number, b: number): [number, number, number] {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  const l = (max + min) / 2;
  if (max === min) return [0, 0, l];
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  const h = max === r ? (g - b) / d + (g < b ? 6 : 0) : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, s, l];
}

// Filter buttons on the Work page, in display order.
export const groups = {
  packaging: 'Packaging',
  print: 'Brochures',
  invitations: 'Invitations',
  social: 'Social Media',
} as const;

export type Group = keyof typeof groups;
export type Craft = '' | 'studio' | 'dieline' | 'composite';

// The shape of a project file as the import script and the admin page save it.
interface ModuleEntry {
  image: string | null;
  title: string;
  subtitle: string;
  role: string;
  dimensions: string;
  stack: boolean;
  craft: Craft;
  pitch: string;
  alt: string;
}

interface ProductEntry {
  name: string;
  format: string;
  highlights: string[];
  specs: { label: string; value: string }[];
  modules: ModuleEntry[];
}

interface ProjectEntry {
  title: string;
  group: Group;
  featured: boolean;
  order: number | null;
  client: string;
  category: string;
  year: string;
  summary: string;
  products: ProductEntry[];
}

export interface Module {
  img: ImageMetadata;
  title: string;
  subtitle: string;
  role: string;
  dimensions: string;
  stack: boolean;
  craft: Craft;
  pitch: string;
  alt: string;
}

export interface Product extends Omit<ProductEntry, 'modules'> {
  modules: Module[];
}

export interface Project {
  slug: string;
  group: Group;
  featured: boolean;
  title: string;
  client: string;
  category: string;
  year: string;
  summary: string;
  products: Product[];
  // Card cover first, then up to two more pieces (full-width cards show three side by side).
  images: WorkImage[];
}

// The card cover is the first A+ banner (the lifestyle hero); a set without banners uses its presentation sheet.
function cardPicks(products: Product[]): Module[] {
  const all = products.flatMap((p) => p.modules);
  const first = products.map((p) => p.modules.find((m) => m.stack) ?? p.modules.find((m) => m.craft === 'composite') ?? p.modules[0]);
  // Several products: one piece from each. One product: hero, then a die-line and a studio render.
  const picks =
    products.length > 1
      ? first
      : [first[0], all.find((m) => m.craft === 'dieline'), all.find((m) => m.craft === 'studio'), ...all];
  return [...new Set(picks.filter((m): m is Module => !!m))].slice(0, 3);
}

async function toProject(file: string, entry: ProjectEntry): Promise<Project & { order: number }> {
  const slug = file.split('/').pop()!.replace(/\.json$/, '');
  const keys = new Map<ImageMetadata, string>();
  const products = entry.products.map((p) => ({
    ...p,
    modules: p.modules
      .filter((m) => m.image && files[m.image])
      .map((m) => {
        const img = files[m.image!].default;
        keys.set(img, m.image!);
        return { ...m, img, alt: m.alt?.trim() || `${p.name} — ${m.title}` };
      }),
  }));
  const images = await Promise.all(
    cardPicks(products).map(async (m) => ({ img: m.img, caption: m.title, alt: m.alt, tint: await tintOf(keys.get(m.img)!) })),
  );
  return { ...entry, slug, order: entry.order ?? 100, products, images };
}

// A project stays hidden until it has at least one image (its cover).
const all = (await Promise.all(Object.entries(entries).map(([file, entry]) => toProject(file, entry))))
  .filter((p) => p.images.length > 0)
  .sort((a, b) => a.order - b.order || a.title.localeCompare(b.title));

export const featured = all.filter((p) => p.featured);
export const moreWork = all.filter((p) => !p.featured);
// Featured first, so next/previous on project pages follows the Work page order.
export const projects = [...featured, ...moreWork];
