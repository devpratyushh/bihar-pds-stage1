# Independent calculation from the private file. Only aggregate results leave R.
check <- function(file) {
  keep <- c("Sector","State","F_n","C_n","D_n","weight","food","consumables",
            "durables","mpce","total","eligible","q")
  cols <- names(read.csv(file,nrows=0))
  types <- ifelse(cols %in% keep,"numeric","NULL")
  types[cols=="eligible"] <- "logical"
  d <- read.csv(file,colClasses=types)
  v <- with(d,food/F_n + consumables/C_n + durables/D_n)
  stopifnot(nrow(d)==261953, max(abs(d$mpce-v))<1e-7)
  a <- sapply(split(d,d$Sector),function(z) {
    c(mpce=weighted.mean(z$mpce,z$weight*z$F_n),
      kg=sum(z$total*z$weight,na.rm=TRUE)/sum(z$F_n*z$weight))
  })
  stopifnot(all(round(a[1,])==c(4122,6996)),all(round(a[2,],2)==c(9.35,8.02)))
  b <- subset(d,State==10 & eligible)
  b <- b[order(b$mpce),]
  cuts <- sapply(1:4,function(i) round(b$mpce[which(cumsum(b$weight)*5>=i*sum(b$weight))[1]],2))
  q <- 1+findInterval(round(b$mpce,2),cuts,left.open=TRUE)
  stopifnot(all(q==b$q),nrow(b)==17185)
  capture.output(print(R.version.string),print(a,digits=10),print(cuts),print(table(q,b$Sector)))
}
if (file.exists("data/interim/stage_1.csv")) cat(check("data/interim/stage_1.csv"),sep="\n")
