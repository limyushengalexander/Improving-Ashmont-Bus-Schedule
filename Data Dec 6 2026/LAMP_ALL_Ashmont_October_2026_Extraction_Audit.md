# Ashmont terminal arrivals · October 2026 LAMP extraction audit

Prepared December 6, 2026. Scope B data preparation for the Route 22/23 transfer study.

LAMP supplies an estimated arrival time for **22 of the 30** scheduled arrivals missing an estimate in the October monthly CSV. Counting a scheduled arrival once when either source has a time gives **853 of 861** (99.07%). Eight lack a time in both sources. For Route 22 at 16:45, LAMP fills **17 of 18** gaps. October 22 is the one remaining gap for that trip.

The [Parquet extract](LAMP_ALL_Ashmont_October_2026.parquet) contains the **864 original LAMP event rows** for these 861 scheduled arrivals. All 61 columns and their nulls, clocks, trip and vehicle identifiers are preserved. The cross-source coverage figures below are diagnostic counts. The existing monthly dataset still contains its original 831 estimates.

## Coverage by scheduled arrival

| Route | GTFS arrivals | Monthly estimate | LAMP rows | Distinct arrivals with LAMP estimate | Both sources | LAMP only (new) | Monthly only | Either source | Neither |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 22 | 378 | 353 | 380 | 373 | 353 | 20 | 0 | 373 | 5 |
| 23 | 483 | 478 | 484 | 479 | 477 | 2 | 1 | 480 | 3 |
| Total | 861 | 831 | 864 | 852 | 830 | 22 | 1 | 853 | 8 |

The original 30 monthly gaps comprise 25 on Route 22 and five on Route 23. Of the 12 gaps outside the recurring 16:45 trip, LAMP fills five. One Route 23 trip has an estimate in the monthly source alone (October 22, scheduled 16:55, monthly estimate 16:43:42). Nine scheduled opportunities lack a LAMP estimate. No trip cancellation can be inferred from a blank time.

## Sources, selection and identity checks

1. Read the local ALL export with PyArrow 26.0.1. The footer reports 118,899,399 rows in 345 row groups, each covering one service date. Coverage spans December 26, 2025 through December 5, 2026 (345 distinct dates), with no null service dates. Used row-group date statistics to select October regular weekdays, then read in batches of at most 32,768 rows. All subsequent filters operate on scheduled service or trip identity.
2. Reconstructed the timetable from the nine local historical GTFS archives dated October 1, 2, 7, 9, 12, 14, 20, 23 and 27. For each service day, used feed validity, calendar.txt and calendar_dates.txt. Took the highest stop_sequence for each active Route 22/23 trip and required stop 334, Ashmont, with GTFS arrival_time in [16:00:00, 19:00:00). Excluded weekends and October 12. Each of the 21 days yielded 18 Route 22 and 23 Route 23 arrivals. Archive 20261014.zip is at the Term Project root. The other eight are in this folder.
3. Selected LAMP events at the matching dated terminal. All selected events are point_type=end, direction_id=0 (Outbound), direction_destination=Ashmont Station. “Incoming” describes arrival at Ashmont. The opposite direction starts there. Date, route, trip_id, terminal gtfs_stop_sequence and stop 334 match the official trips for every exported row. The trip_id_gtfs field itself is null on 13 rows. The dated trip_id and terminal sequence still identify each of those rows. No fallback by nearest actual time was used.
4. Independently checked membership using LAMP plan_stop_departure_sam, the planned stop **departure** in seconds from service-day midnight. The dated GTFS arrival and departure clocks are identical at all 861 selected terminals. The explicit endpoint and scheduled-seconds filter (57,600 inclusive to 68,400 exclusive) selects exactly the same source rows as the GTFS identity match. Trips arriving before 16:00 or after 19:00 in operation remain eligible if their scheduled terminal arrival qualifies.
5. Read the October CSV inside MBTA_Bus_Arrival_Departure_Times_2026.zip (2,571,784 data rows). Matched service date, route, stop 334, Outbound/Endpoint and the scheduled HH:MM:SS. These matched 861 unique schedule keys one-to-one, all with time point ashmt. The monthly half_trip_id and LAMP trip_id are separate identifier fields. The monthly actual field was present for 831 matches.

### Filter counts

| Selection | Rows |
| --- | --- |
| Entire LAMP ALL source | 118,899,399 |
| 21 eligible service dates | 8,176,639 |
| Routes 22 or 23 on those dates | 280,198 |
| Stop 334, both directions and all scheduled times | 9,558 |
| Trips ending at Ashmont, all scheduled times | 4,780 |
| Terminal and scheduled arrival window | 864 |
| Unique scheduled opportunities represented | 861 |

### Clocks and provenance

The source stores its timestamp fields as microsecond Parquet timestamps with isAdjustedToUTC=false and no named timezone (see schema). The schedule uses America/New_York service-day clocks. In the October extract, plan_stop_departure_dt reads exactly four hours earlier than the independently checked scheduled clock on all 864 rows. For example, the October 1 Route 22 trip scheduled at 16:45 has SAM 60,300 and a planned datetime of 12:45. Its integrated arrival is 16:55:23 in stop_arrival_dt and 60,923 in stop_arrival_seconds. The datetime fields do not all use the same visible convention. The file alone cannot establish its upstream conversion history.

The 852 rows with a non-null integrated arrival datetime all agree exactly with stop_arrival_seconds measured from the service date at midnight. Both fields are null on the other 12 rows. Monthly scheduled and actual fields carry a 1900-01-01 date and a Z suffix. For this export, their HH:MM:SS components are compared as service clocks: all scheduled clocks matched GTFS, and the paired actual-time comparison below tests that interpretation. All source time values in the exported Parquet are unaltered.

For all 22 new estimates, stop_arrival_dt is present and equals gtfs_last_in_transit_dt, while both tm_actual_arrival_dt and gtfs_arrival_dt are null. This describes the evidence supporting the integrated estimate. It does not independently establish when the doors opened. For the 16:45 trip on October 22, the row exists, but its integrated and component arrival fields are null. Field definitions are documented in the [MBTA LAMP data dictionary](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_bus_events).

### Agreement where both sources have estimates

Differences below are LAMP stop_arrival_seconds minus the monthly actual service clock. A negative difference means LAMP estimates an earlier arrival. Each trip receives one comparison when both sources have an estimate.

| Route | Paired trips | Exact | 1–18 s apart | More than 18 s apart | Minimum (s) | Maximum (s) |
| --- | --- | --- | --- | --- | --- | --- |
| 22 | 353 | 151 | 170 | 32 | 0 | 616 |
| 23 | 477 | 169 | 274 | 34 | -1071 | 491 |
| Total | 830 | 320 | 444 | 66 | -1071 | 616 |

The largest discrepancies are the October 5 Route 23 17:27 trip (LAMP 17 min 51 s earlier) and the October 1 Route 22 16:15 trip (10 min 16 s later). The different estimates are retained in their respective sources. Source choice therefore matters when interpreting the delay distribution.

## All 30 gaps in the monthly export

A dash indicates no integrated LAMP arrival estimate. Signed delay is the LAMP arrival clock minus the GTFS scheduled arrival clock, in seconds. For example, the October 14 Route 23 trip scheduled at 18:55 remains in the extract even though its estimated arrival was after 19:00.

| Service date | Route | Scheduled arrival | Dated GTFS trip ID | LAMP rows | LAMP arrival clock | Delay (s) |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-10-01 | 22 | 16:45:00 | 78182000 | 1 | 16:55:23 | 623 |
| 2026-10-01 | 23 | 17:58:00 | 78182211 | 1 | — | — |
| 2026-10-02 | 22 | 16:45:00 | 78978464 | 1 | 16:52:26 | 446 |
| 2026-10-02 | 23 | 17:04:00 | 78978668 | 1 | 17:23:22 | 1162 |
| 2026-10-06 | 22 | 16:45:00 | 78182000 | 1 | 16:54:26 | 566 |
| 2026-10-07 | 22 | 16:45:00 | 78182000 | 1 | 16:58:59 | 839 |
| 2026-10-07 | 22 | 18:12:00 | 78181460 | 2 | — | — |
| 2026-10-08 | 22 | 16:45:00 | 78182000 | 1 | 16:51:57 | 417 |
| 2026-10-09 | 22 | 16:45:00 | 78978464 | 1 | 16:46:51 | 111 |
| 2026-10-13 | 22 | 16:45:00 | 78182000 | 1 | 16:49:58 | 298 |
| 2026-10-14 | 22 | 16:45:00 | 78182000 | 1 | 17:02:53 | 1073 |
| 2026-10-14 | 23 | 18:55:00 | 78182206 | 1 | 19:14:06 | 1146 |
| 2026-10-15 | 22 | 16:25:00 | 78181958 | 1 | 17:02:59 | 2279 |
| 2026-10-15 | 22 | 16:45:00 | 78182000 | 1 | 16:50:35 | 335 |
| 2026-10-15 | 22 | 17:15:00 | 78181960 | 1 | 17:18:05 | 185 |
| 2026-10-15 | 22 | 18:53:00 | 78181466 | 1 | 18:50:34 | -146 |
| 2026-10-16 | 22 | 16:45:00 | 79307124 | 1 | 16:45:12 | 12 |
| 2026-10-16 | 22 | 18:12:00 | 79306584 | 1 | — | — |
| 2026-10-20 | 22 | 16:45:00 | 78182000 | 1 | 16:43:22 | -98 |
| 2026-10-20 | 23 | 16:15:00 | 78182226 | 1 | — | — |
| 2026-10-21 | 22 | 16:05:00 | 78181435 | 1 | — | — |
| 2026-10-21 | 22 | 16:45:00 | 78182000 | 1 | 16:59:26 | 866 |
| 2026-10-22 | 22 | 16:45:00 | 78182000 | 1 | — | — |
| 2026-10-22 | 22 | 17:46:00 | 78181453 | 1 | — | — |
| 2026-10-23 | 22 | 16:45:00 | 78978464 | 1 | 16:48:09 | 189 |
| 2026-10-27 | 22 | 16:45:00 | 78182000 | 1 | 16:40:43 | -257 |
| 2026-10-27 | 23 | 18:19:00 | 78182231 | 1 | — | — |
| 2026-10-28 | 22 | 16:45:00 | 78182000 | 1 | 16:48:18 | 198 |
| 2026-10-29 | 22 | 16:45:00 | 78182000 | 1 | 16:55:43 | 643 |
| 2026-10-30 | 22 | 16:45:00 | 78978464 | 1 | 16:49:45 | 285 |

The three monthly observations for Route 22 at 16:45 were on October 5, 19 and 26. All three also have LAMP estimates. Across the 21 weekdays the scheduled 16:45 trip has three date-specific identifiers: 78182000, 78978464 and 79307124. Restricting the extraction to a single October 15 trip identifier would omit legitimate records.

## Multiple event rows

Three scheduled trips each have two LAMP rows. They carry different vehicle labels. All six rows are included. Three other scheduled arrivals each have one row marked as a partial trip, and those rows are included as well. The 864 rows contain no identical full-row copies. For coverage counting, each scheduled arrival contributes at most once if it has a recorded time. No trip had two conflicting non-null integrated estimates.

| Date | Route | Schedule | Trip ID | Integrated arrival clocks in source order |
| --- | --- | --- | --- | --- |
| 2026-10-01 | 23 | 16:21:00 | 78182218 | 16:49:12 / — |
| 2026-10-07 | 22 | 18:12:00 | 78181460 | — / — |
| 2026-10-26 | 22 | 18:53:00 | 78181466 | — / 18:52:02 |

## File integrity and export verification

- Original file LAMP_ALL_Bus_Events.parquet is 9,260,274,956 bytes. Streaming SHA-256: `8c944e47f3af9914b1a9ce74a2fa3e339a51c893f9e2b0bd9b127d69feaa9111`. Its size and modification time were unchanged after validation.
- Both PAR1 markers and the footer were readable. PyArrow decoded every source row and all 61 columns in 8,192-row batches, matching each row-group count. Inspection of all 42,835 source page headers found no embedded page CRCs. The SHA-256 identifies this local copy. No publisher-supplied checksum was available for comparison.
- Export: **98,882 bytes**, SHA-256 `2f68bd7cab530b5b2f16e2591125c232139ae66d2d0fa3585be42ccbf91e81b6`. Reopened with page-checksum verification. All 864 rows, in source order, and every field value and null matched the selected source table. The 61-column Arrow schema, field metadata and Parquet key-value metadata matched exactly, including the serialized Arrow schema. A second, independently filtered scan of the original also matched the export across all 61 columns and all row multiplicities. Export compression is Zstandard.

## Original schema and extracted null counts

Column order follows the original. All fields are nullable. Source writer: parquet-cpp-arrow version 21.0.0. The Parquet file metadata contained the serialized Arrow schema and no additional key-value entries. Timestamp types below have no timezone annotation.

| Field | Arrow type | Parquet storage | Null rows in extract |
| --- | --- | --- | --- |
| service_date | date32[day] | INT32 | 0 |
| route_id | large_string | BYTE_ARRAY | 0 |
| trip_id | large_string | BYTE_ARRAY | 0 |
| tm_pullout_id | large_string | BYTE_ARRAY | 0 |
| start_time | int64 | INT64 | 13 |
| start_dt | timestamp[us] | INT64 | 13 |
| stop_count | uint32 | INT32 | 0 |
| direction_id | int8 | INT32 | 0 |
| stop_id | large_string | BYTE_ARRAY | 0 |
| checkpoint_id | large_string | BYTE_ARRAY | 0 |
| gtfs_stop_sequence | int64 | INT64 | 0 |
| stop_sequence | uint32 | INT32 | 0 |
| vehicle_label | large_string | BYTE_ARRAY | 0 |
| gtfs_first_in_transit_dt | timestamp[us] | INT64 | 13 |
| gtfs_last_in_transit_dt | timestamp[us] | INT64 | 13 |
| previous_stop_id | large_string | BYTE_ARRAY | 0 |
| latitude | double | DOUBLE | 13 |
| longitude | double | DOUBLE | 13 |
| tm_stop_sequence | int64 | INT64 | 0 |
| timepoint_order | uint32 | INT32 | 0 |
| timepoint_id | int64 | INT64 | 0 |
| pattern_id | int64 | INT64 | 0 |
| tm_actual_arrival_dt | timestamp[us] | INT64 | 36 |
| tm_actual_departure_dt | timestamp[us] | INT64 | 36 |
| tm_actual_arrival_time_sam | int64 | INT64 | 36 |
| tm_actual_departure_time_sam | int64 | INT64 | 36 |
| tm_planned_sequence_end | int64 | INT64 | 0 |
| timepoint_abbr | large_string | BYTE_ARRAY | 0 |
| timepoint_name | large_string | BYTE_ARRAY | 0 |
| schedule_joined | large_string | BYTE_ARRAY | 0 |
| trip_id_gtfs | large_string | BYTE_ARRAY | 13 |
| block_id | large_string | BYTE_ARRAY | 0 |
| service_id | large_string | BYTE_ARRAY | 0 |
| route_pattern_id | large_string | BYTE_ARRAY | 0 |
| route_pattern_typicality | int64 | INT64 | 0 |
| direction | large_string | BYTE_ARRAY | 0 |
| direction_destination | large_string | BYTE_ARRAY | 0 |
| plan_stop_count | uint32 | INT32 | 0 |
| plan_start_time | int64 | INT64 | 0 |
| plan_start_dt | timestamp[us] | INT64 | 0 |
| stop_name | large_string | BYTE_ARRAY | 0 |
| plan_stop_departure_dt | timestamp[us] | INT64 | 0 |
| plan_stop_departure_sam | int64 | INT64 | 0 |
| plan_travel_time_seconds | int64 | INT64 | 0 |
| plan_route_direction_headway_seconds | int64 | INT64 | 0 |
| plan_direction_destination_headway_seconds | int64 | INT64 | 0 |
| stop_arrival_dt | timestamp[us] | INT64 | 12 |
| stop_departure_dt | timestamp[us] | INT64 | 864 |
| gtfs_first_in_transit_seconds | int64 | INT64 | 13 |
| stop_arrival_seconds | int64 | INT64 | 12 |
| stop_departure_seconds | int64 | INT64 | 864 |
| travel_time_seconds | int64 | INT64 | 12 |
| stopped_duration_seconds | int64 | INT64 | 864 |
| route_direction_headway_seconds | int64 | INT64 | 12 |
| direction_destination_headway_seconds | int64 | INT64 | 12 |
| gtfs_departure_dt | timestamp[us] | INT64 | 864 |
| gtfs_arrival_dt | timestamp[us] | INT64 | 864 |
| is_full_trip | bool | BOOLEAN | 0 |
| point_type | large_string | BYTE_ARRAY | 0 |
| public_operator_id | int64 | INT64 | 18 |
| waiver_remark | large_string | BYTE_ARRAY | 857 |

