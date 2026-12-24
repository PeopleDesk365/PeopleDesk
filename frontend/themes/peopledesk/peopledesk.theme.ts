// The peopledesk theme. `astryx experimental theme editor` wrote this file once and never changes it again.
// The checked settings live in peopledesk.settings.json and the generated peopledesk.settings.ts;
// change them with `astryx experimental theme editor set peopledesk ...`. Add your own changes below: they win over the settings.
import {defineTheme} from '@astryxdesign/core/theme';
import {peopledeskSettings} from './peopledesk.settings';

export const peopledeskTheme = defineTheme({
  extends: peopledeskSettings,
  name: 'peopledesk',
});
