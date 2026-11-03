-- Keep the Markdown readable; use vector figures and shaded boxes in PDF.
function Image(image)
  if FORMAT:match("latex") then
    image.src = image.src:gsub("%.png$", ".pdf")
  end
  return image
end

function Div(div)
  if FORMAT:match("latex") and div.classes:includes("infobox") then
    local blocks = {pandoc.RawBlock("latex", "\\begin{briefbox}")}
    for _, block in ipairs(div.content) do
      table.insert(blocks, block)
    end
    table.insert(blocks, pandoc.RawBlock("latex", "\\end{briefbox}"))
    return blocks
  end
end
