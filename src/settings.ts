// The settings at the plaza's PC: language and time of day. Built with DOM APIs only.
import { type Language, language, t, writeSettings, readSettings } from './i18n.ts';

export function createSettingsDialog(dialog: HTMLDialogElement, onOpen: () => void, onHour: (hour: number | null) => void) {
  const body = dialog.querySelector<HTMLElement>('#settings-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });

  const field = (label: string, control: HTMLElement) => {
    const wrapper = document.createElement('label');
    wrapper.className = 'setting';
    const name = document.createElement('span');
    name.textContent = label;
    wrapper.append(name, control);
    return wrapper;
  };

  return {
    open() {
      const settings = readSettings();
      const title = document.createElement('h2');
      title.textContent = t('settings.title');

      const languageSelect = document.createElement('select');
      (['es', 'en'] as Language[]).forEach((code) => {
        const option = document.createElement('option');
        option.value = code;
        option.textContent = code === 'es' ? 'Español' : 'English';
        option.selected = code === language();
        languageSelect.append(option);
      });
      languageSelect.addEventListener('change', () => {
        writeSettings({ ...readSettings(), language: languageSelect.value as Language });
        location.reload();
      });

      const timeSelect = document.createElement('select');
      [['auto', t('settings.timeAuto')], ['manual', t('settings.timeManual')]].forEach(([value, text]) => {
        const option = document.createElement('option');
        option.value = value;
        option.textContent = text;
        timeSelect.append(option);
      });
      const hourInput = document.createElement('input');
      hourInput.type = 'range';
      hourInput.min = '0';
      hourInput.max = '23.5';
      hourInput.step = '0.5';
      hourInput.value = String(settings.hour ?? 12);
      const hourText = document.createElement('span');
      const show = () => {
        hourText.textContent = ` ${String(Math.floor(Number(hourInput.value))).padStart(2, '0')}:${Number(hourInput.value) % 1 ? '30' : '00'}`;
        hourInput.disabled = timeSelect.value === 'auto';
      };
      timeSelect.value = settings.hour === null ? 'auto' : 'manual';
      const apply = () => {
        const hour = timeSelect.value === 'auto' ? null : Number(hourInput.value);
        writeSettings({ ...readSettings(), hour });
        onHour(hour);
        show();
      };
      timeSelect.addEventListener('change', apply);
      hourInput.addEventListener('input', apply);
      show();

      const hourRow = document.createElement('div');
      hourRow.className = 'setting';
      hourRow.append(hourInput, hourText);

      body.replaceChildren(
        title,
        field(t('settings.language'), languageSelect),
        field(t('settings.time'), timeSelect),
        hourRow,
      );
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
