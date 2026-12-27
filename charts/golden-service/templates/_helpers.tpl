{{- define "golden-service.name" -}}
{{- default .Chart.Name .Values.serviceName | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "golden-service.fullname" -}}
{{- if .Values.serviceName -}}
{{- .Values.serviceName | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "golden-service.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "golden-service.selectorLabels" -}}
app.kubernetes.io/name: {{ include "golden-service.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "golden-service.labels" -}}
helm.sh/chart: {{ include "golden-service.chart" . }}
{{ include "golden-service.selectorLabels" . }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/part-of: devforge-idp
app.kubernetes.io/owner: {{ required "metadata.owner is required for FinOps compliance" .Values.metadata.owner | quote }}
cost-center: {{ required "metadata.costCenter is required for FinOps compliance" .Values.metadata.costCenter | quote }}
{{- end -}}

{{- define "golden-service.serviceAccountName" -}}
{{- if .Values.serviceAccount.create -}}
{{- default (include "golden-service.fullname" .) .Values.serviceAccount.name -}}
{{- else -}}
{{- default "default" .Values.serviceAccount.name -}}
{{- end -}}
{{- end -}}
