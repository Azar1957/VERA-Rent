/// VERA-Rent Rating Engine – ObjectScript implementation for IRIS
/// Implements multi-factor renter reputation scoring with sliding window
Class VER_Rent.RatingEngine Extends %RegisteredObject
{

/// Maximum number of rentals in the sliding window
Parameter MAXWINDOW = 50;

/// Initialize a new user's reputation globals
ClassMethod InitNewUser(userID As %String, name As %String = "", email As %String = "") As %Status
{
    TSTART
    ; Initialize stats (sum, count as $LB)
    Set ^ReputationStats(userID, "Acc") = $LB(0, 0)
    Set ^ReputationStats(userID, "Fin") = $LB(0, 0)
    Set ^ReputationStats(userID, "Perf") = $LB(0, 0)
    ; Initial cache: score=50, timestamp=$H, k=0.5
    Set ^ReputationCache(userID) = $LB(50, $H, 0.5)
    TCOMMIT
    Quit $$$OK
}

/// Calculate Accuracy score for a single rental
ClassMethod CalcAccuracy(cvScore As %Float, ownerScore As %Float, damagePenalty As %Float) As %Float
{
    Set insuranceFactor = 100 - damagePenalty
    If (insuranceFactor < 0) Set insuranceFactor = 0
    Set acc = (0.7 * cvScore) + (0.2 * ownerScore) + (0.1 * insuranceFactor)
    If (acc > 100) Set acc = 100
    If (acc < 0) Set acc = 0
    Quit $FN(acc, "", 2)
}

/// Calculate Financial discipline score
ClassMethod CalcFinancial(currentFin As %Float, daysOverdue As %Integer, hasDebt As %Boolean) As %Float
{
    If (daysOverdue > 0) {
        Set fin = currentFin - (daysOverdue * 10)
    } Else {
        Set fin = currentFin + 2
    }
    If (hasDebt) {
        Set fin = fin - 30
    }
    If (fin > 100) Set fin = 100
    If (fin < 0) Set fin = 0
    Quit $FN(fin, "", 2)
}

/// Calculate Performance/contract compliance score
ClassMethod CalcPerformance(currentPerf As %Float, returnOverdueDays As %Integer, geoViolations As %Integer, contractViolations As %Integer) As %Float
{
    If (returnOverdueDays = 0) && (geoViolations = 0) && (contractViolations = 0) {
        Set perf = currentPerf + 1
    } Else {
        Set perf = currentPerf - (returnOverdueDays * 5) - (geoViolations * 20) - (contractViolations * 30)
    }
    If (perf > 100) Set perf = 100
    If (perf < 0) Set perf = 0
    Quit $FN(perf, "", 2)
}

/// Get stability factor K based on total number of rentals
ClassMethod GetStabilityFactor(totalRents As %Integer) As %Float
{
    Set k = 0.5 + (totalRents / 100)
    If (k > 1.2) Set k = 1.2
    Quit k
}

/// Main entry: update rating after a rental is completed
ClassMethod UpdateRentHistory(userID As %String, orderID As %String, newAcc As %Float, newFin As %Float, newPerf As %Float) As %Float
{
    TSTART
    
    ; Get current aggregates
    Set accStats = $GET(^ReputationStats(userID, "Acc"), $LB(0,0))
    Set sumAcc = $LG(accStats,1), cntAcc = $LG(accStats,2)
    Set finStats = $GET(^ReputationStats(userID, "Fin"), $LB(0,0))
    Set sumFin = $LG(finStats,1), cntFin = $LG(finStats,2)
    Set perfStats = $GET(^ReputationStats(userID, "Perf"), $LB(0,0))
    Set sumPerf = $LG(perfStats,1), cntPerf = $LG(perfStats,2)
    
    ; If window is full, remove oldest entry
    If (cntAcc >= ..#MAXWINDOW) {
        Set oldestDate = $ORDER(^RentHistory(userID, ""))
        If (oldestDate '= "") {
            Set oldestOrder = $ORDER(^RentHistory(userID, oldestDate, ""))
            If (oldestOrder '= "") {
                Set oldestData = ^RentHistory(userID, oldestDate, oldestOrder)
                Set oldAcc = $LG(oldestData,1)
                Set oldFin = $LG(oldestData,2)
                Set oldPerf = $LG(oldestData,3)
                Set sumAcc = sumAcc - oldAcc
                Set sumFin = sumFin - oldFin
                Set sumPerf = sumPerf - oldPerf
                Set cntAcc = cntAcc - 1
                Set cntFin = cntFin - 1
                Set cntPerf = cntPerf - 1
                Kill ^RentHistory(userID, oldestDate, oldestOrder)
            }
        }
    }
    
    ; Add new scores
    Set sumAcc = sumAcc + newAcc
    Set sumFin = sumFin + newFin
    Set sumPerf = sumPerf + newPerf
    Set cntAcc = cntAcc + 1
    Set cntFin = cntFin + 1
    Set cntPerf = cntPerf + 1
    
    ; Save updated aggregates
    Set ^ReputationStats(userID, "Acc") = $LB(sumAcc, cntAcc)
    Set ^ReputationStats(userID, "Fin") = $LB(sumFin, cntFin)
    Set ^ReputationStats(userID, "Perf") = $LB(sumPerf, cntPerf)
    
    ; Record in history
    Set completeDate = $ZD($H, 8)
    Set ^RentHistory(userID, completeDate, orderID) = $LB(newAcc, newFin, newPerf, 0)
    
    ; Recalculate overall rating
    Set finalScore = ..RecalculateOverallRating(userID)
    
    TCOMMIT
    Quit finalScore
}

/// Recalculate and cache the overall rating
ClassMethod RecalculateOverallRating(userID As %String) As %Float
{
    Set accStat = $GET(^ReputationStats(userID, "Acc"), $LB(0,0))
    Set finStat = $GET(^ReputationStats(userID, "Fin"), $LB(0,0))
    Set perfStat = $GET(^ReputationStats(userID, "Perf"), $LB(0,0))
    
    Set cntAcc = $LG(accStat, 2)
    If (cntAcc = 0) Quit 50
    
    Set avgAcc = $LG(accStat,1) / cntAcc
    Set avgFin = $LG(finStat,1) / $LG(finStat,2)
    Set avgPerf = $LG(perfStat,1) / $LG(perfStat,2)
    
    ; Weighted base score
    Set baseScore = (0.4 * avgAcc) + (0.3 * avgFin) + (0.3 * avgPerf)
    
    ; Get total rents for stability factor
    Set totalRents = $INCREMENT(^UserProfile(userID, "TotalRents"), 0)
    If (totalRents = "") Set totalRents = cntAcc
    Set k = ..GetStabilityFactor(totalRents)
    
    Set finalScore = baseScore * k
    If (finalScore > 100) Set finalScore = 100
    If (finalScore < 0) Set finalScore = 0
    Set finalScore = $FN(finalScore, "", 2)
    
    ; Get old score for audit
    Set cache = $GET(^ReputationCache(userID))
    Set oldScore = $LG(cache, 1)
    
    ; Update cache
    Set ^ReputationCache(userID) = $LB(finalScore, $H, k)
    
    ; Audit if change > 1 point
    If ($ZABS(finalScore - oldScore) > 1) {
        Set ^ReputationAudit(userID, $ZD($H,3), $ZH) = $LB(oldScore, finalScore, "PostRent")
    }
    
    Quit finalScore
}

/// Get current rating (from cache or recalculate)
ClassMethod GetCurrentRating(userID As %String) As %Float
{
    If ($DATA(^ReputationCache(userID)) = 0) {
        Do ..InitNewUser(userID)
    }
    Set cache = ^ReputationCache(userID)
    Quit $LG(cache, 1)
}

/// Event handler: called when a rental order is completed
ClassMethod OnRentalCompleted(orderID As %String) As %Status
{
    ; Get order data
    Set orderData = $GET(^RentalOrder(orderID))
    If (orderData = "") Quit $$$ERROR(5001, "Order not found")
    
    ; Extract fields (assuming JSON stored, parse key fields)
    ; In practice these would be extracted from the JSON structure
    ; For now, use direct global subscript access pattern
    Set userID = $LG(orderData, 2)
    Set cvScore = $LG(orderData, 15)
    If (cvScore = "") Set cvScore = 85
    Set ownerScore = $LG(orderData, 16)
    If (ownerScore = "") Set ownerScore = 80
    Set damagePenalty = $LG(orderData, 17)
    If (damagePenalty = "") Set damagePenalty = 0
    Set daysOverdue = $LG(orderData, 18)
    If (daysOverdue = "") Set daysOverdue = 0
    Set geoViolation = $LG(orderData, 19)
    If (geoViolation = "") Set geoViolation = 0
    Set returnOverdue = $LG(orderData, 20)
    If (returnOverdue = "") Set returnOverdue = 0
    
    ; Calculate per-order scores
    Set acc = ..CalcAccuracy(cvScore, ownerScore, damagePenalty)
    
    ; For Fin, get current average as base
    Set finStat = $GET(^ReputationStats(userID, "Fin"), $LB(0,0))
    Set cntFin = $LG(finStat, 2)
    Set currentFin = $SELECT(cntFin>0:$LG(finStat,1)/cntFin, 1:70)
    Set fin = ..CalcFinancial(currentFin, daysOverdue, 0)
    
    ; For Perf, get current average as base
    Set perfStat = $GET(^ReputationStats(userID, "Perf"), $LB(0,0))
    Set cntPerf = $LG(perfStat, 2)
    Set currentPerf = $SELECT(cntPerf>0:$LG(perfStat,1)/cntPerf, 1:80)
    Set perf = ..CalcPerformance(currentPerf, returnOverdue, geoViolation, 0)
    
    ; Update history and recalculate
    Do ..UpdateRentHistory(userID, orderID, acc, fin, perf)
    
    ; Update total rents in profile
    Set $LI(^UserProfile(userID), 4) = $LG(^UserProfile(userID), 4) + 1
    
    Quit $$$OK
}

}
