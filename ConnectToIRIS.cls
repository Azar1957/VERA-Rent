Class VER_Rent.ConnectToIRIS
{
    ClassMethod ConnectToServer() As %Status
    {
        set host = "localhost"
        set port = 1972
        set namespace = "USER"
        set username = "_SYSTEM"
        set password = "SYS"

        set conn = ##class(%Net.RemoteConnection).%New()
        set status = conn.Connect(host, port, namespace, username, password)
        if status '= 1 {
            write "Connection failed: ", status, !
            quit status
        }

        set stmt = ##class(%SQL.Statement).%New()
        set sc = stmt.%Prepare("SELECT 1")
        if sc '= 1 {
            write "SQL prepare failed: ", sc, !
            do conn.Disconnect()
            quit sc
        }

        set rs = stmt.%Execute()
        if rs.%Next() {
            write "Result: ", rs.%Get("1"), !
        } else {
            write "No result returned", !
        }

        do rs.%Close()
        do stmt.%Close()
        do conn.Disconnect()

        quit 1
    }
}
