-- Marks filled-in text for the Word build.
--
-- In experiment_proposal.md, text that Guille did not write is either a
-- span `[...]{.fill}` or a block `::: fill ... :::`. This filter gives
-- that text the character style "Fill" (dark blue in reference.docx), and
-- inline code inside it the style "FillCode", so his own text stays black
-- and the fills stay visible until he rewords them. Run build.sh with
-- PLAIN=1 to get an all-black file.

local function style(name)
  return pandoc.Attr("", {}, { { "custom-style", name } })
end

local function has_class(el, name)
  for _, class in ipairs(el.classes) do
    if class == name then
      return true
    end
  end
  return false
end

-- Word applies one character style per run, so code cannot sit inside a
-- "Fill" span: the inlines are cut into alternating runs instead.
local function colour(inlines)
  local out = {}
  local run = {}
  local function flush()
    if #run > 0 then
      table.insert(out, pandoc.Span(run, style("Fill")))
      run = {}
    end
  end
  for _, inline in ipairs(inlines) do
    if inline.t == "Code" then
      flush()
      local code = pandoc.Span({ pandoc.Str(inline.text) }, style("FillCode"))
      table.insert(out, code)
    else
      table.insert(run, inline)
    end
  end
  flush()
  return out
end

local function colour_block(block)
  block.content = colour(block.content)
  return block
end

function Span(el)
  if has_class(el, "fill") then
    return colour(el.content)
  end
end

function Div(el)
  if has_class(el, "fill") then
    local walked = pandoc.walk_block(el, {
      Para = colour_block,
      Plain = colour_block,
      Header = colour_block,
    })
    return walked.content
  end
end
