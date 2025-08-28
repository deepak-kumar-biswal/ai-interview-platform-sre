{- define "assessment.name" -}
{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}
{- end -}
{- define "assessment.fullname" -}
{- printf "%s" (include "assessment.name" .) -}
{- end -}
{- define "assessment.labels" -}
app.kubernetes.io/name: { include "assessment.name" . }
helm.sh/chart: { .Chart.Name }-{ .Chart.Version | replace "+" "_" }
app.kubernetes.io/instance: { .Release.Name }
app.kubernetes.io/managed-by: { .Release.Service }
{- end -}
{- define "assessment.selectorLabels" -}
app.kubernetes.io/name: { include "assessment.name" . }
app.kubernetes.io/instance: { .Release.Name }
{- end -}
