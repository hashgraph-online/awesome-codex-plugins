# Callaway-Sant'Anna template (did package). NOT run in CI (R absent). Run via r-tidyverse-analysis run_r.py.
suppressPackageStartupMessages({ library(did); library(jsonlite) })
# ---- CONFIG ----
d <- read.csv("data.csv")
out <- att_gt(yname = "y", gname = "first_treated", idname = "id", tname = "year",
              xformla = ~ 1, data = d, control_group = "nevertreated")
# [UNVERIFIED] field names egt/att.egt/se.egt below are from memory: print str(es) on the first run and fix them.
es <- aggte(out, type = "dynamic")
tab <- data.frame(event_time = es$egt, coef = es$att.egt, se = es$se.egt)
write.csv(tab, "es.csv", row.names = FALSE)
cat(toJSON(tab, digits = 8))
