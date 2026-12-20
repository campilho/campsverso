/** O rosto do FOS 9000 fora do mapa (o M36, ADR-0107): o olho e as duas bobinas, recortados da folha
 * da máquina, no mesmo quadro que a sala mostra. O desenho é o do manifesto de arte; sem ele, vazio. */
import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";

/** O recorte do rosto no quadro de 64 x 96 da máquina: o visor com as bobinas. */
const FACE = { x: 6, y: 14, width: 52, height: 42 } as const;
const FRAME_WIDTH = 64;
const FRAME_HEIGHT = 96;

export class FosPortrait {
  readonly element: HTMLCanvasElement;
  private readonly image = new Image();
  private look: NonNullable<NonNullable<ArtManifest["kinds"]>[string]["service"]> | undefined;
  private state = "parado";
  private drawn = "";
  private timer = 0;

  constructor() {
    this.element = el("canvas", { className: "fos-portrait" });
    this.element.width = FACE.width;
    this.element.height = FACE.height;
    this.element.setAttribute("aria-hidden", "true");
    this.image.addEventListener("load", () => {
      this.drawn = "";
      this.draw();
    });
  }

  setArt(art: ArtManifest): void {
    const machine = art.kinds?.fos_machine;
    const sheet = machine?.sheet === undefined ? undefined : art.sheets?.[machine.sheet];
    this.look = machine?.service;
    if (sheet !== undefined) {
      this.image.src = sheet.image;
    }
  }

  show(state: string): void {
    this.state = state;
    this.draw();
  }

  /** Anda com os quadros só enquanto alguém olha. */
  start(): void {
    this.stop();
    this.draw();
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      this.timer = window.setInterval(() => { this.draw(); }, 250);
    }
  }

  stop(): void {
    clearInterval(this.timer);
    this.timer = 0;
  }

  private draw(): void {
    const picture = this.element.getContext("2d");
    if (picture === null || !this.image.complete || this.image.naturalWidth === 0) {
      return;
    }
    const step = this.look?.frames[this.state] ?? this.look?.frames.parado;
    const frames = step?.frames ?? [0];
    const turn = this.timer === 0 ? 0 : Math.floor((Date.now() / 1000) * (step?.fps ?? 1));
    const frame = frames[turn % frames.length] ?? 0;
    const key = String(frame);
    if (key === this.drawn) {
      return;
    }
    this.drawn = key;
    const columns = Math.max(1, Math.floor(this.image.naturalWidth / FRAME_WIDTH));
    const x = (frame % columns) * FRAME_WIDTH + FACE.x;
    const y = Math.floor(frame / columns) * FRAME_HEIGHT + FACE.y;
    picture.clearRect(0, 0, FACE.width, FACE.height);
    picture.drawImage(this.image, x, y, FACE.width, FACE.height, 0, 0, FACE.width, FACE.height);
  }
}
