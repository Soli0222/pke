{{- define "misskey.redis.configInit" -}}
- name: configure-redis
  image: "{{ .Values.web.image.repository }}:{{ .Values.web.image.tag | default .Chart.AppVersion }}"
  imagePullPolicy: {{ .Values.web.image.pullPolicy }}
  securityContext:
    {{- toYaml .Values.web.securityContext | nindent 4 }}
  workingDir: /misskey/packages/backend
  command:
    - node
    - --input-type=module
    - -e
    - |
      import { readFileSync, writeFileSync } from 'node:fs';
      import { load, dump } from 'js-yaml';

      try {
        const password = process.env.REDIS_PASSWORD;
        const config = load(readFileSync('/misskey/.config/default.yml', 'utf8'));
        if (!password || !config.redis || typeof config.redis !== 'object' || Array.isArray(config.redis)) {
          throw new Error();
        }
        config.redis.pass = password;
        writeFileSync('/run/misskey-config/default.yml', dump(config), { mode: 0o600 });
      } catch {
        console.error('Cannot set the Redis password in the Misskey configuration.');
        process.exit(1);
      }
  env:
    - name: REDIS_PASSWORD
      valueFrom:
        secretKeyRef:
          name: {{ include "misskey.redis.secretName" . | quote }}
          key: {{ include "misskey.redis.secretKey" . | quote }}
  volumeMounts:
    - name: config
      mountPath: /misskey/.config
      readOnly: true
    - name: runtime-config
      mountPath: /run/misskey-config
{{- end -}}

{{- define "misskey.redis.runtimeConfigEnv" -}}
- name: MISSKEY_CONFIG_YML
  value: /run/misskey-config/default.yml
{{- end -}}

{{- define "misskey.redis.runtimeConfigMount" -}}
- name: runtime-config
  mountPath: /run/misskey-config
  readOnly: true
{{- end -}}

{{- define "misskey.redis.runtimeConfigVolume" -}}
- name: runtime-config
  emptyDir:
    medium: Memory
{{- end -}}
