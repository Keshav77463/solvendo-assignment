1. First go through Problem A in the PDF. Explain the requirements, constraints, output format, and scoring method.

2. Check register_a.csv, register_b.csv, and sample_key.csv. Look for missing fields, name variations, unmatched records, and multiple matches.

3. Separate training, validation, and final holdout records. Keep related records together so that information does not leak between the splits.

4. Start with normalization, candidate retrieval, fuzzy name features, metadata, and logistic regression. Measure the initial results.

5. Precision looks good, but recall needs improvement. Check the training errors and find which correct pairs are being missed.

6. Improve the handling of legal suffixes and abbreviations. Add metadata retrieval routes, and make sure missing fields do not automatically reject a possible match.

7. Try different logistic-regression settings and tune the decision threshold for validation F1. Compare the results with the first version.

8. Compare logistic regression with a small boosted-tree model using the same split and features. Select the model using validation F1.

9. Profile the implementation. Reduce candidate-scoring overhead and check that the complete command meets the single-core offline limit.

10. Save the selected model, preprocessing configuration, and threshold. Evaluate the final holdout once, without adjusting the model afterward.

11. Generate matches.csv, run the supplied format checker, and test the packaged implementation on Linux with networking disabled.
