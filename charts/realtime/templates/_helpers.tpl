{- define "realtime.name" -}
{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}
{- end -}
{- define "realtime.fullname" -}
{- printf "%s" (include "realtime.name" .) -}
{- end -}
{- define "realtime.labels" -}
app.kubernetes.io/name: { include "realtime.name" . }
helm.sh/chart: { .Chart.Name }-{ .Chart.Version | replace "+" "_" }
app.kubernetes.io/instance: { .Release.Name }
app.kubernetes.io/managed-by: { .Release.Service }
{- end -}
{- define "realtime.selectorLabels" -}
app.kubernetes.io/name: { include "realtime.name" . }
app.kubernetes.io/instance: { .Release.Name }
{- end -}
