/* Set Root to a text parameter pointing to the extracted data directory, ending in a slash.
   Create this as a separate query to compare file-based and embedded results. */
let
    Raw = Csv.Document(File.Contents(Root & "analysis.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw,[PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Headers,{{"ordered_on",type date},{"sales_dollars",Currency.Type},{"sales_bottles", Int64.Type},{"pack",Int64.Type},{"actual_cost",Currency.Type},{"reference_cost",Currency.Type}},"en-US"),
    Labels = Table.ReplaceValue(Types,"UNKNOWN","Unspecified",Replacer.ReplaceValue,{"store_city"}),
    Split = Table.SplitColumn(Labels,"tags",Splitter.SplitTextByDelimiter(",", QuoteStyle.Csv),{"CityTag","TypeTag"}),
    Cases = Table.AddColumn(Split,"Case band",each if [sales_bottles] >= [pack] then "At least one case" else "Below one case",type text),
    Price = Table.AddColumn(Cases,"USD per bottle",each if [sales_bottles]>0 then [sales_dollars]/[sales_bottles] else null,type number),
    Indexed = Table.AddIndexColumn(Price,"Display order",1,1,Int64.Type)
in
    Indexed
