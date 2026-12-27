let
    Source = Csv.Document(
        File.Contents("C:\Users\YOUR_USERNAME\Documents\App_Insights_PowerBI\data\raw\googleplaystore.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    // Exclude malformed shifted row: Category is numeric instead of a category label.
    QuarantineMalformed = Table.SelectRows(Headers, each
        let c = Text.Trim(Text.From([Category]))
        in not (try Number.FromText(c) otherwise null <> null)
    ),
    RatingClean = Table.AddColumn(QuarantineMalformed, "Rating_Clean", each
        let r = try Number.FromText(Text.From([Rating])) otherwise null
        in if r = null or r < 0 or r > 5 then null else r, type number),
    ReviewsClean = Table.AddColumn(RatingClean, "Reviews_Numeric", each
        try Int64.From(Number.FromText(Text.From([Reviews]))) otherwise null, Int64.Type),
    InstallsClean = Table.AddColumn(ReviewsClean, "Installs_Numeric", each
        try Int64.From(Number.FromText(Text.Remove(Text.From([Installs]), {",", "+"}))) otherwise null, Int64.Type),
    PriceClean = Table.AddColumn(InstallsClean, "Price_Numeric", each
        try Number.FromText(Text.Remove(Text.From([Price]), {"$"}), "en-US") otherwise null, type number),
    SizeMB = Table.AddColumn(PriceClean, "Size_MB", each
        let s = Text.Upper(Text.Trim(Text.From([Size])))
        in if s = "VARIES WITH DEVICE" then null
           else if Text.EndsWith(s, "M") then try Number.FromText(Text.BeforeDelimiter(s,"M"),"en-US") otherwise null
           else if Text.EndsWith(s, "K") then try Number.FromText(Text.BeforeDelimiter(s,"K"),"en-US") / 1024 otherwise null
           else null, type number),
    ParsedDate = Table.TransformColumns(SizeMB, {{"Last Updated", each try Date.FromText(_) otherwise null, type date}}),
    ExactDuplicatesRemoved = Table.Distinct(ParsedDate)
in
    ExactDuplicatesRemoved
