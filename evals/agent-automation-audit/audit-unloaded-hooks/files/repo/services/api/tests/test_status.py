from parcels.status import next_status


def test_delivered_is_final():
    assert next_status("delivered") == "delivered"
