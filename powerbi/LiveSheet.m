/* Supply a private Power Query text parameter PublishedCsvUrl with the approved public tab URL.
   Only publish non-personal fields. Unpublish after review. */
let
    Source = Csv.Document(Web.Contents(PublishedCsvUrl),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Data = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Safe = Table.SelectColumns(Data,{"ordered_on","store_city","category_name","sales_bottles","sales_dollars"}),
    Typed = Table.TransformColumnTypes(Safe,{{"ordered_on",type date},{"sales_bottles",Int64.Type},{"sales_dollars",Currency.Type}},"en-US")
in Typed
