-- Data-quality report: rejected records by source file and field.
SELECT
    source_file,
    field,
    COUNT(*) AS rejected_count
FROM rejected_records
GROUP BY source_file, field
ORDER BY rejected_count DESC;
