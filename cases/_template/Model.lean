import Nonject

/-! # <id>: <project> -/

namespace Module

open Nonject Nonject.Core Nonject.Fmt

def parts (g : Guard) : List Part :=
  ["SELECT * FROM t WHERE c = '", .hole g, "'"]

def siteVulnerable : SiteSpec where
  name := "<site>, <vulnerable version>"
  fmt := Blocks.Sql.postgres.format
  parts := parts .raw

def siteFixed : SiteSpec where
  name := "<site>, <fixed version>"
  fmt := Blocks.Sql.postgres.format
  parts := parts Blocks.Sql.quoteDoubling

end Module
