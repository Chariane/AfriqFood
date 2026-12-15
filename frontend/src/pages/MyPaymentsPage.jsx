import React, { useContext, useEffect, useState } from "react";
import { Alert, Box, Button, Chip, CircularProgress, Container, Paper, Stack, Typography } from "@mui/material";
import PaymentIcon from "@mui/icons-material/Payment";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { UserContext } from "../contexts/UserContext.jsx";
import { apiUrl } from "../config/api";

const PAYMENT_API_URL = apiUrl(process.env.REACT_APP_PAIEMENT_API_URL);

const paymentColors = {
  approved: "success",
  pending: "warning",
  declined: "error",
  canceled: "default",
  failed: "error",
};

const MyPaymentsPage = () => {
  const { token } = useContext(UserContext);
  const navigate = useNavigate();
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const fetchPayments = async () => {
      if (!token) {
        setError("Connectez-vous pour consulter vos paiements.");
        setLoading(false);
        return;
      }
      try {
        const response = await axios.get(`${PAYMENT_API_URL}/paiement/my-payments`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (active) setPayments(Array.isArray(response.data) ? response.data : []);
      } catch (requestError) {
        if (active) setError(requestError.response?.data?.detail || "Impossible de charger vos paiements pour le moment.");
      } finally {
        if (active) setLoading(false);
      }
    };
    fetchPayments();
    return () => { active = false; };
  }, [token]);

  return (
    <Container maxWidth="md" sx={{ py: { xs: 4, md: 7 } }}>
      <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 3 }}>
        <PaymentIcon color="warning" />
        <Typography variant="h4" component="h1" fontWeight={800}>Mes paiements</Typography>
      </Stack>
      {loading ? (
        <Box sx={{ display: "grid", placeItems: "center", py: 8 }}><CircularProgress color="warning" /></Box>
      ) : error ? (
        <Alert severity="error" action={!token ? <Button color="inherit" size="small" onClick={() => navigate("/login")}>Se connecter</Button> : null}>{error}</Alert>
      ) : payments.length === 0 ? (
        <Paper variant="outlined" sx={{ p: { xs: 3, md: 5 }, textAlign: "center", borderRadius: 3 }}>
          <Typography variant="h6" fontWeight={700}>Aucun paiement pour le moment</Typography>
          <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>Vos paiements apparaîtront ici après une commande.</Typography>
          <Button variant="contained" color="warning" onClick={() => navigate("/menus")}>Découvrir les menus</Button>
        </Paper>
      ) : (
        <Stack spacing={2}>
          {payments.map((payment) => (
            <Paper key={payment.id} variant="outlined" sx={{ p: { xs: 2, md: 3 }, borderRadius: 3 }}>
              <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" spacing={1.5}>
                <Box>
                  <Typography variant="h6" fontWeight={750}>Commande #{payment.order_id}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    {payment.created_at ? new Date(payment.created_at).toLocaleString("fr-FR") : "Date inconnue"}
                  </Typography>
                </Box>
                <Chip
                  label={payment.status === "approved" ? "Confirmé" : payment.status === "pending" ? "En attente" : payment.status}
                  color={paymentColors[payment.status] || "default"}
                  sx={{ alignSelf: { xs: "flex-start", sm: "center" }, fontWeight: 700 }}
                />
              </Stack>
              <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" spacing={1} sx={{ mt: 2 }}>
                <Typography color="text.secondary">Commande : {payment.order_status || "—"}</Typography>
                <Typography fontWeight={800}>{Number(payment.amount || 0).toLocaleString("fr-FR")} FCFA</Typography>
              </Stack>
            </Paper>
          ))}
        </Stack>
      )}
    </Container>
  );
};

export default MyPaymentsPage;
