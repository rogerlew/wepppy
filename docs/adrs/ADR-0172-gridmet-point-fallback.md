# ADR-0172: Recover GridMET point data from public THREDDS

Status: Accepted

Date: 2026-12-08

## Decision and rationale

On exhaustion of the primary point API's existing retry policy, retrieve the same variables and dates from the public THREDDS aggregates. Each variable uses the existing bounded point acquisition policy. Select the nearest grid cell from a small surrounding grid subset, check daily coverage and decode the declared NetCDF units, scale and offset once. Reject missing values. This is a provider fallback for the same meteorological product. The existing dataframe transforms still own all derived variables.

An observed Daymet build exhausted its GridMET wind retries. Independent requests confirmed that a two-day wind lookup failed while the underlying records were available. For the same cell, the THREDDS point CSV and station NetCDF gave a packed wind speed of 73 without a usable scale factor. The gridded NetCDF retained the 0.1 scale needed to yield 7.3 m/s. More primary retries would still depend on the failing endpoint. An alternate weather product would change scientific inputs.

## Decision provenance

The requesting operator authorized a public THREDDS fallback in the Codex session on 2026-12-08 Pacific. The operator owns the acquisition choice. Codex investigated the source formats and implemented the change.

## Consequences and rollback

Failure can add one sequential acquisition per variable, each with bounded retries. When both providers fail the caller receives an explicit acquisition error. Admission and non-retryable primary errors continue to propagate immediately. Revert the change to restore primary-only acquisition. Monitor the fallback warning and terminal failures in job logs.

## Evidence

See the [work package](../work-packages/20261208_gridmet_thredds_fallback/package.md) and [source job](https://wepp.cloud/rq-engine/api/jobinfo/28bb5889-5e17-444a-8454-f17ac7cf82a5).
