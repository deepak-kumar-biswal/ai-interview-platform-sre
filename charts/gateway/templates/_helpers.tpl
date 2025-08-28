{- define "gateway.name" -}
{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}
{- end -}
{- define "gateway.fullname" -}
{- printf "%s" (include "gateway.name" .) -}
{- end -}
{- define "gateway.labels" -}
app.kubernetes.io/name: { include "gateway.name" . }
helm.sh/chart: { .Chart.Name }-{ .Chart.Version | replace "+" "_" }
app.kubernetes.io/instance: { .Release.Name }
app.kubernetes.io/managed-by: { .Release.Service }
{- end -}
{- define "gateway.selectorLabels" -}
app.kubernetes.io/name: { include "gateway.name" . }
app.kubernetes.io/instance: { .Release.Name }
{- end -}
