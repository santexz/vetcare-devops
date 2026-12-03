{{/* Nome base dos recursos: o próprio nome da release (vetcare-dev, vetcare-prd...) */}}
{{- define "vetcare.nome" -}}
{{ .Release.Name }}
{{- end -}}

{{/* Etiquetas usadas para selecionar os pods */}}
{{- define "vetcare.seletor" -}}
app.kubernetes.io/name: vetcare
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{/* Etiquetas comuns a todos os recursos */}}
{{- define "vetcare.rotulos" -}}
{{ include "vetcare.seletor" . }}
app.kubernetes.io/version: {{ .Values.imagem.etiqueta | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
vetcare/ambiente: {{ .Values.ambiente }}
{{- end -}}

{{/* Imagem da aplicação */}}
{{- define "vetcare.imagem" -}}
{{ printf "%s:%s" .Values.imagem.repositorio .Values.imagem.etiqueta }}
{{- end -}}

{{/*
Variáveis comuns à aplicação e ao Job de seed.
O endereço do banco é montado pelo próprio Kubernetes a partir do Secret,
então a senha não aparece em nenhum arquivo.
*/}}
{{- define "vetcare.envComum" -}}
- name: VETCARE_AMBIENTE
  value: {{ .Values.ambiente | quote }}
- name: VETCARE_VERSAO
  value: {{ .Values.imagem.etiqueta | quote }}
- name: VETCARE_SECRET
  valueFrom:
    secretKeyRef: { name: {{ include "vetcare.nome" . }}-segredos, key: chave-sessao }
- name: DB_SENHA
  valueFrom:
    secretKeyRef: { name: {{ include "vetcare.nome" . }}-segredos, key: senha-banco }
- name: DATABASE_URL
  value: "postgresql+psycopg://vetcare:$(DB_SENHA)@{{ include "vetcare.nome" . }}-banco:5432/vetcare"
{{- end -}}
